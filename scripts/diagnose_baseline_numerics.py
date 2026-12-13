"""Diagnose the four archived references; never relax the baseline acceptance gate."""

from __future__ import annotations

import argparse
from contextlib import nullcontext
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import run_morphology_baseline as baseline
from scripts.validate_dataset import validate_result_records


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def diagnose(output):
    samples = baseline.preflight()[:4]
    archive = ROOT / "experiments/experiment_001_nafie_morphology"
    old_metadata = json.loads((archive / "metadata.json").read_text(encoding="utf-8"))
    old_rows = {r["sample_id"]: r for r in baseline.read_jsonl(archive / "results.jsonl")}
    protected = [baseline.DATASET, baseline.REVIEW, baseline.EVIDENCE,
                 *archive.iterdir(), ROOT / "scripts/run_morphology_baseline.py",
                 *list((ROOT / "src/turkish_llm_morphology").rglob("*.py"))]
    before = {p.relative_to(ROOT).as_posix(): digest(p) for p in protected if p.is_file()}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "record_kind": "four_reference_numerics_diagnostic_not_full_baseline",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": [sys.executable, *sys.argv], "status": "running",
        "model_id": baseline.MODEL_ID, "model_revision": baseline.REVISION,
        "reference_tolerance": baseline.REFERENCE_TOLERANCE,
        "sample_ids": [s["sample_id"] for s in samples], "conditions": [],
        "protected_sha256_before": before,
    }
    dump(output / "diagnostic.json", report)
    try:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_MODULES_CACHE"] = str(ROOT / ".cache/huggingface/modules")
        import torch
        from torch.nn.attention import sdpa_kernel, SDPBackend

        report["environment"] = {
            "python": platform.python_version(), "platform": platform.platform(),
            **{name: version(name) for name in ("torch", "transformers", "tokenizers", "huggingface_hub", "safetensors")},
            "cuda_runtime": torch.version.cuda, "cuda_available": torch.cuda.is_available(),
        }
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is required; no CPU fallback")
        report["gpu"] = {"name": torch.cuda.get_device_name(0),
                         "capability": list(torch.cuda.get_device_capability(0))}
        report["torch_build"] = torch.__config__.show()
        original_reduction = torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction
        report["default_settings"] = {
            "fp16_reduced_precision_reduction": original_reduction,
            "math_sdp_fp16_bf16_reduction": torch.backends.cuda.fp16_bf16_reduction_math_sdp_allowed(),
            "cudnn_version": torch.backends.cudnn.version(),
            "cudnn_deterministic": torch.backends.cudnn.deterministic,
            "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
            "flash_sdp_enabled": torch.backends.cuda.flash_sdp_enabled(),
            "efficient_sdp_enabled": torch.backends.cuda.mem_efficient_sdp_enabled(),
            "math_sdp_enabled": torch.backends.cuda.math_sdp_enabled(),
            "cudnn_sdp_enabled": torch.backends.cuda.cudnn_sdp_enabled(),
        }
        model, tokenizer, load_metadata = baseline.load_nafie()
        report["loading"] = load_metadata
        config = {**old_metadata["tokenization_config"],
                  "transformers_version": version("transformers"), "tokenizers_version": version("tokenizers")}
        conditions = [
            ("default_a", None, original_reduction),
            ("default_b", None, original_reduction),
            ("math_only", SDPBackend.MATH, original_reduction),
            ("efficient_only", SDPBackend.EFFICIENT_ATTENTION, original_reduction),
            ("cudnn_only", SDPBackend.CUDNN_ATTENTION, original_reduction),
            ("fp16_reduction_disabled", None, False),
        ]
        try:
            for name, backend, reduction in conditions:
                condition = {"name": name, "rows": [], "status": "running"}
                started = perf_counter()
                torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction = reduction
                try:
                    with nullcontext() if backend is None else sdpa_kernel(backend):
                        for sample in samples:
                            value = baseline.evaluate_sample(model, tokenizer, sample, config)
                            validate_result_records([value], samples)
                            row = {"sample_id": sample["sample_id"], "target": sample["target"],
                                   "status": value["status"], "model_result": value}
                            old = old_rows[sample["sample_id"]]["model_result"]
                            row["word_nll_delta_from_archive"] = value["word_nll"] - old["word_nll"]
                            row["alignment_equal_to_archive"] = value["alignment"] == old["alignment"]
                            row["config_equal_to_archive"] = value["evaluation_config_id"] == old["evaluation_config_id"]
                            condition["rows"].append(row)
                    condition["reference_comparisons"] = baseline.compare_references(condition["rows"])
                    condition["all_four_within_existing_tolerance"] = all(r["pass"] for r in condition["reference_comparisons"])
                    condition["status"] = "computed"
                except RuntimeError as exc:
                    condition.update(status="runtime_error", error={"type": type(exc).__name__, "message": str(exc)})
                condition["duration_seconds"] = perf_counter() - started
                report["conditions"].append(condition)
                dump(output / "diagnostic.json", report)
                print(json.dumps({k: v for k, v in condition.items() if k not in ("rows", "reference_comparisons")}), flush=True)
            # CPU tracing observes operator dispatch, not a CUDA performance benchmark.
            torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction = original_reduction
            try:
                with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU]) as trace:
                    baseline.evaluate_sample(model, tokenizer, samples[0], config)
                report["default_attention_operators"] = sorted({e.key for e in trace.key_averages() if "attention" in e.key})
            except Exception as exc:
                report["profiler_error"] = {"type": type(exc).__name__, "message": str(exc)}
        finally:
            torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction = original_reduction
        defaults = report["conditions"][:2]
        report["default_two_runs_exactly_equal"] = (
            all(c["status"] == "computed" and len(c["rows"]) == 4 for c in defaults)
            and [r["model_result"] for r in defaults[0]["rows"]] == [r["model_result"] for r in defaults[1]["rows"]])
        report["status"] = "diagnostic_complete"
    except Exception as exc:
        report.update(status="error", error={"type": type(exc).__name__, "message": str(exc)})
    finally:
        report["changed_protected_files"] = [p for p, h in before.items() if digest(ROOT / p) != h]
        if report["changed_protected_files"]:
            report["status"] = "protected_file_changed"
        report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        dump(output / "diagnostic.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True, help="fresh diagnostic directory; must not exist")
    args = parser.parse_args()
    report = diagnose(args.output_dir)
    print(json.dumps({k: report.get(k) for k in ("status", "default_two_runs_exactly_equal", "default_attention_operators", "error")}))
    raise SystemExit(0 if report["status"] == "diagnostic_complete" else 1)


if __name__ == "__main__":
    main()
