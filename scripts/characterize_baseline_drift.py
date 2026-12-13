"""Characterize all 40 scores in separate runs; this is not baseline acceptance."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import platform
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import run_morphology_baseline as baseline
from scripts.validate_dataset import validate_result_records

ARCHIVE = ROOT / "experiments/experiment_001_nafie_morphology"
STRUCTURAL_FIELDS = ("model_id", "model_revision", "measurement_policy", "evaluation_config_id",
                     "tokenization_config", "token_count", "alignment")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(output):
    samples = baseline.preflight()
    protected = [baseline.DATASET, baseline.REVIEW, baseline.EVIDENCE,
                 *ARCHIVE.iterdir(), ROOT / "scripts/run_morphology_baseline.py",
                 *list((ROOT / "src/turkish_llm_morphology").rglob("*.py"))]
    before = {p.relative_to(ROOT).as_posix(): sha256(p) for p in protected if p.is_file()}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    metadata = {
        "record_kind": "full_pilot_drift_characterization_not_baseline_acceptance",
        "status": "running", "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": [sys.executable, *sys.argv], "source_sha256": sha256(Path(__file__)),
        "model_id": baseline.MODEL_ID, "model_revision": baseline.REVISION,
        "historical_reference_tolerance": baseline.REFERENCE_TOLERANCE,
        "historical_gate_waived": False,
        "purpose": "Quantify numerical drift and local repeatability; original baseline runner and its first-four gate are unchanged.",
        "protected_sha256_before": before, "successful_count": 0,
    }
    baseline.save_metadata(output, metadata)
    try:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_MODULES_CACHE"] = str(ROOT / ".cache/huggingface/modules")
        import torch

        metadata["environment"] = {
            "python": platform.python_version(), "platform": platform.platform(),
            **{name: version(name) for name in ("torch", "transformers", "tokenizers", "huggingface_hub", "safetensors")},
            "cuda_runtime": torch.version.cuda,
        }
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA unavailable; no CPU fallback")
        metadata["gpu"] = torch.cuda.get_device_name(0)
        metadata["torch_build"] = torch.__config__.show()
        metadata["compute_settings"] = {
            "profile": "single_cuda_fp16_logsoftmax_fp32_v1", "batch_size": 1,
            "fp16_reduced_precision_reduction": torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction,
            "math_sdp_fp16_bf16_reduction": torch.backends.cuda.fp16_bf16_reduction_math_sdp_allowed(),
            "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
            "cudnn_deterministic": torch.backends.cudnn.deterministic,
            "cudnn_version": torch.backends.cudnn.version(),
            "flash_sdp_enabled": torch.backends.cuda.flash_sdp_enabled(),
            "efficient_sdp_enabled": torch.backends.cuda.mem_efficient_sdp_enabled(),
            "math_sdp_enabled": torch.backends.cuda.math_sdp_enabled(),
            "cudnn_sdp_enabled": torch.backends.cuda.cudnn_sdp_enabled(),
        }
        model, tokenizer, loading = baseline.load_nafie()
        metadata["loading"] = loading
        config = {**json.loads((ARCHIVE / "metadata.json").read_text(encoding="utf-8"))["tokenization_config"],
                  "transformers_version": version("transformers"), "tokenizers_version": version("tokenizers")}
        with (output / "results.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
            for index, sample in enumerate(samples, 1):
                result = baseline.evaluate_sample(model, tokenizer, sample, config)
                validate_result_records([result], samples)
                if result["status"] != "ok":
                    raise RuntimeError(f"Invalid measurement: {sample['sample_id']}: {result['status']}")
                row = {"sample_id": sample["sample_id"], "target": sample["target"],
                       "sample_sha256": baseline.record_sha256(sample), "status": result["status"],
                       "model_result": result}
                stream.write(baseline.encode(row) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
                metadata["successful_count"] = index
                baseline.save_metadata(output, metadata)
                if index % 10 == 0:
                    print(f"Drift characterization: {index}/40 computed", flush=True)
        metadata["status"] = "diagnostic_computed"
        metadata["results_sha256"] = sha256(output / "results.jsonl")
    except Exception as exc:
        metadata.update(status="error", error={"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()})
    finally:
        metadata["changed_protected_files"] = [p for p, h in before.items() if not (ROOT / p).exists() or sha256(ROOT / p) != h]
        if metadata["changed_protected_files"]:
            metadata["status"] = "protected_file_changed"
        metadata["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        baseline.save_metadata(output, metadata)
    return metadata


def index_rows(rows, expected_ids):
    indexed = {row["sample_id"]: row for row in rows}
    if len(indexed) != len(rows) or set(indexed) != set(expected_ids):
        raise ValueError("Every expected sample must appear exactly once; no duplicate/missing/extra IDs")
    return indexed


def compare_rows(reference, run_a, run_b, expected_ids=baseline.EXPECTED_IDS):
    old, first, second = [index_rows(rows, expected_ids) for rows in (reference, run_a, run_b)]
    comparisons = []
    for sample_id in sorted(expected_ids):
        rows = [source[sample_id] for source in (old, first, second)]
        values = [row.get("model_result") for row in rows]
        valid = all(row.get("status") == "ok" and value and value.get("status") == "ok"
                    for row, value in zip(rows, values))
        item = {"sample_id": sample_id, "all_three_statuses_ok": bool(valid),
                "historical_within_tolerance": False, "local_exact_result_match": False,
                "structure_equal": False}
        if valid:
            archived, a, b = values
            metrics_finite = all(isinstance(value[field], (int, float)) and math.isfinite(value[field])
                                 for value in values for field in ("word_nll", "token_normalized_nll"))
            structure_equal = all(a.get(field) == archived.get(field) == b.get(field) for field in STRUCTURAL_FIELDS)
            structure_equal = structure_equal and all(row["target"] == rows[0]["target"] for row in rows)
            structure_equal = structure_equal and all(row["sample_sha256"] == rows[0]["sample_sha256"] for row in rows)
            local_equal = structure_equal and metrics_finite and a == b
            historical_equal = structure_equal and metrics_finite and all(
                math.isclose(value[field], archived[field], **baseline.REFERENCE_TOLERANCE)
                for value in (a, b) for field in ("word_nll", "token_normalized_nll"))
            item.update(structure_equal=structure_equal, metrics_finite=metrics_finite,
                        local_exact_result_match=local_equal, historical_within_tolerance=historical_equal)
            if metrics_finite:
                item.update(historical_word_nll=archived["word_nll"], local_word_nll=a["word_nll"],
                            word_nll_delta=a["word_nll"] - archived["word_nll"],
                            normalized_nll_delta=a["token_normalized_nll"] - archived["token_normalized_nll"],
                            local_word_nll_delta=b["word_nll"] - a["word_nll"])
        comparisons.append(item)
    deltas = [abs(r["word_nll_delta"]) for r in comparisons if "word_nll_delta" in r]
    return {
        "compared_count": len(comparisons), "local_exact_result_match_count": sum(r["local_exact_result_match"] for r in comparisons),
        "historical_within_tolerance_count": sum(r["historical_within_tolerance"] for r in comparisons),
        "structure_equal_count": sum(r["structure_equal"] for r in comparisons),
        "max_absolute_word_nll_drift": max(deltas, default=None),
        "mean_absolute_word_nll_drift": sum(deltas) / len(deltas) if deltas else None,
        "historical_tolerance": baseline.REFERENCE_TOLERANCE, "comparisons": comparisons,
    }


def compare_directories(run_a, run_b, output):
    metadata = [json.loads((p / "metadata.json").read_text(encoding="utf-8")) for p in (run_a, run_b)]
    if not all(m["status"] == "diagnostic_computed" and m["successful_count"] == 40 and not m["changed_protected_files"] for m in metadata):
        raise ValueError("Two complete, unchanged-input diagnostic runs are required")
    if any(metadata[0][key] != metadata[1][key] for key in ("model_revision", "environment", "gpu", "compute_settings", "protected_sha256_before", "source_sha256")):
        raise ValueError("Two-run settings, sources and inputs must match")
    report = compare_rows(baseline.read_jsonl(ARCHIVE / "results.jsonl"),
                          baseline.read_jsonl(run_a / "results.jsonl"), baseline.read_jsonl(run_b / "results.jsonl"))
    report.update(record_kind="drift_characterization_not_baseline_acceptance",
                  checked_at_utc=datetime.now(timezone.utc).isoformat(),
                  runs=[str(run_a), str(run_b)], baseline_acceptance_not_granted=True,
                  run_results_sha256=[sha256(p / "results.jsonl") for p in (run_a, run_b)])
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    worker = commands.add_parser("measure", help="one fresh-process 40-record diagnostic")
    worker.add_argument("--output-dir", type=Path, required=True)
    comparison = commands.add_parser("compare", help="compare two diagnostic runs with the historical archive")
    comparison.add_argument("--run-a", type=Path, required=True)
    comparison.add_argument("--run-b", type=Path, required=True)
    comparison.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "measure":
        report = measure(args.output_dir)
        print(json.dumps({key: report.get(key) for key in ("status", "successful_count", "error")}))
        raise SystemExit(0 if report["status"] == "diagnostic_computed" else 1)
    report = compare_directories(args.run_a, args.run_b, args.output)
    print(json.dumps({key: value for key, value in report.items() if key != "comparisons"}, indent=2))


if __name__ == "__main__":
    main()
