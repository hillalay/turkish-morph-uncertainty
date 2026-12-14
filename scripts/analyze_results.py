"""Prepare and describe the saved Nafie morphology pilot, entirely offline."""

from __future__ import annotations

import argparse
import csv
import io
import json
import statistics
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from tempfile import NamedTemporaryFile

from turkish_llm_morphology.result_contract import RESULT_V3_SCHEMA_ID, v3_result_config
from turkish_llm_morphology.token_boundary import RESULT_SCHEMA_ID, evaluation_config_id

if __package__:
    from . import run_morphology_baseline as baseline
else:
    import run_morphology_baseline as baseline


DEFAULT_OUTPUT = baseline.ROOT / "results" / "analysis" / "experiment_002_nafie_morphology_uncertainty"
SAMPLE_FIELDS = ("sample_id", "prefix", "target", "lemma", "pos", "affix_count")
MEASUREMENT_FIELDS = (
    "token_count", "word_nll", "token_normalized_nll", "mean_token_predictive_entropy",
    "first_token_predictive_entropy", "mean_subsequent_token_entropy", "mean_token_target_rank",
)
ANALYSIS_FIELDS = (*SAMPLE_FIELDS, "word_char_length", *MEASUREMENT_FIELDS, "is_single_token")
SUMMARY_FIELDS = ("affix_count", "word_char_length", *MEASUREMENT_FIELDS)
FAILURE_STATUSES = ("alignment_error", "computation_error")
RESULT_FILES = ("results.jsonl", "results.csv")


def load_experiment(directory, samples, *, include_uncertainty):
    metadata_path = directory / "metadata.json"
    metadata = json.loads(metadata_path.read_bytes())
    output_hashes = {name: baseline.sha256(directory / name) for name in RESULT_FILES}
    if output_hashes != metadata["output_sha256"]:
        raise ValueError(f"{directory}: output SHA-256 differs from metadata")

    input_hashes = {name.replace("\\", "/"): digest for name, digest in metadata["input_sha256"].items()}
    expected_inputs = {path.relative_to(baseline.ROOT).as_posix() for path in (
        baseline.DATASET, baseline.REVIEW, baseline.EVIDENCE,
    )}
    dataset_path = baseline.DATASET.relative_to(baseline.ROOT).as_posix()
    if input_hashes.keys() != expected_inputs or input_hashes[dataset_path] != metadata["dataset_sha256"]:
        raise ValueError(f"{directory}: input hash manifest differs from the approved pilot inputs")

    rows = baseline.read_jsonl(directory / "results.jsonl")
    by_id = {row["sample_id"]: row for row in rows}
    expected_ids = {sample["sample_id"] for sample in samples}
    if len(rows) != len(by_id) or by_id.keys() - expected_ids:
        raise ValueError(f"{directory}: duplicate or unknown experiment sample IDs")

    schema_id = RESULT_V3_SCHEMA_ID if include_uncertainty else RESULT_SCHEMA_ID
    if include_uncertainty and metadata["result_schema_id"] != schema_id:
        raise ValueError(f"{directory}: experiment metadata must declare the v3 result schema")
    tokenizer = metadata.get("tokenization_config")
    if tokenizer is None and not rows and metadata["status"] != "ok":
        if metadata.get("result_config") is not None:
            raise ValueError(f"{directory}: result configuration is missing its tokenizer metadata")
        # A startup error can precede tokenizer configuration and leave no result rows.
        identity = {"schema_id": schema_id, "evaluation_config_id": None}
    elif include_uncertainty:
        identity = v3_result_config(tokenizer)
        if (metadata["result_config"] != identity
                or metadata["measurement_policy"] != identity["measurement_config"]["measurement_policy"]):
            raise ValueError(f"{directory}: v3 result configuration does not match metadata")
    else:
        policy = metadata["measurement_policy"]
        identity = {
            "schema_id": schema_id, "model_id": metadata["model_id"],
            "model_revision": metadata["model_revision"], "tokenization_config": tokenizer,
            "measurement_policy": policy, "evaluation_config_id": evaluation_config_id(policy, tokenizer),
        }
    if tokenizer is not None and any(metadata[field] != identity[field] for field in ("model_id", "model_revision")):
        raise ValueError(f"{directory}: model identity differs from the result configuration")

    checks = baseline.validate_outputs(
        rows, samples, directory, input_hashes, include_uncertainty=include_uncertainty,
        config_id=identity["evaluation_config_id"],
    )
    if not checks["inputs_unchanged"] or not checks["csv_jsonl_equal"] or checks["sample_hash_match_count"] != len(rows):
        raise ValueError(f"{directory}: input hashes, sample hashes or CSV/JSONL equality failed")
    for row in rows:
        result = row["model_result"]
        if row["status"] == "computation_error" and result is None and row["error"]:
            continue
        if (row["status"] not in ("ok", "alignment_error") or result is None
                or any(result.get(field) != value for field, value in identity.items())):
            raise ValueError(f"{directory}: inconsistent result identity or status for {row['sample_id']}")

    status_counts = Counter(row["status"] for row in rows)
    not_attempted = sorted(expected_ids - by_id.keys())
    counts = {
        "successful_count": status_counts["ok"],
        "failed_count": sum(status_counts[status] for status in FAILURE_STATUSES),
        "not_attempted_count": len(not_attempted),
    }
    if include_uncertainty:
        counts.update({f"{status}_count": status_counts[status] for status in FAILURE_STATUSES})
    if any(metadata[name] != count for name, count in counts.items()):
        raise ValueError(f"{directory}: recorded coverage counts differ from the results")
    if metadata["status"] == "ok" and (counts["failed_count"] or not_attempted):
        raise ValueError(f"{directory}: successful run does not cover every sample")

    return by_id, {
        "experiment_id": metadata["experiment_id"], "recorded_run_status": metadata["status"],
        "inference_git_head": metadata["git_head"], "metadata_sha256": baseline.sha256(metadata_path),
        "output_sha256": output_hashes, "input_sha256": input_hashes,
        "result_schema_id": identity["schema_id"], "evaluation_config_id": identity["evaluation_config_id"],
        "checks": checks,
        "coverage": {
            **counts, "expected_count": len(samples),
            "failed_samples": [
                {"sample_id": sample_id, "status": row["status"], "error": row["error"]}
                for sample_id, row in sorted(by_id.items()) if row["status"] in FAILURE_STATUSES
            ],
            "not_attempted_sample_ids": not_attempted,
        },
    }


def prepare_records(samples, by_id):
    records = []
    for sample in sorted(samples, key=lambda item: item["sample_id"]):
        record = {field: sample[field] for field in SAMPLE_FIELDS}
        record.update(word_char_length=len(sample["target"]), is_single_token=None)
        record.update(dict.fromkeys(MEASUREMENT_FIELDS))
        row = by_id.get(sample["sample_id"])
        if row and row["status"] == "ok":
            model = row["model_result"]
            uncertainty = model["uncertainty"]
            first, *subsequent = uncertainty["token_predictive_entropies"]
            record.update(
                token_count=model["token_count"], word_nll=model["word_nll"],
                token_normalized_nll=model["token_normalized_nll"],
                mean_token_predictive_entropy=uncertainty["mean_token_predictive_entropy"],
                first_token_predictive_entropy=first,
                mean_subsequent_token_entropy=statistics.mean(subsequent) if subsequent else None,
                mean_token_target_rank=uncertainty["mean_token_target_rank"],
                is_single_token=model["token_count"] == 1,
            )
        records.append(record)
    return records


def describe_metric(values):
    values = sorted(value for value in values if value is not None)
    if not values:
        return {"count": 0, **dict.fromkeys(("mean", "median", "sample_stddev", "min", "max", "q1", "q3", "iqr"))}
    q1, q3 = values[0], values[0]
    if len(values) > 1:
        q1, _, q3 = statistics.quantiles(values, n=4, method="inclusive")
    return {
        "count": len(values), "mean": statistics.mean(values), "median": statistics.median(values),
        "sample_stddev": statistics.stdev(values) if len(values) > 1 else None,
        "min": values[0], "max": values[-1], "q1": q1, "q3": q3, "iqr": q3 - q1,
    }


def descriptive_statistics(records):
    def summarize(rows):
        measured = [row for row in rows if row["token_count"] is not None]
        return {
            "sample_count": len(rows), "measured_count": len(measured),
            "metrics": {field: describe_metric(row[field] for row in measured) for field in SUMMARY_FIELDS},
        }

    groups = {}
    for fields in (("pos",), ("affix_count",), ("token_count",), ("lemma",), ("pos", "affix_count")):
        # Preserve the planned POS × affix grid, including cells without any samples.
        levels = [sorted({row[field] for row in records if row[field] is not None}) for field in fields]
        grouped = {key: [] for key in product(*levels)}
        for row in records:
            key = tuple(row[field] for field in fields)
            if key in grouped:
                grouped[key].append(row)
        groups["by_" + "_and_".join(fields)] = [
            {**dict(zip(fields, key)), **summarize(rows)} for key, rows in grouped.items()
        ]

    token_classes = Counter(row["is_single_token"] for row in records)
    pos_affixes = groups["by_pos_and_affix_count"]
    prefixes = defaultdict(list)
    for row in records:
        prefixes[row["prefix"]].append(row["sample_id"])
    repeated = [
        {"prefix": prefix, "sample_count": len(ids), "sample_ids": sorted(ids)}
        for prefix, ids in sorted(prefixes.items()) if len(ids) > 1
    ]
    return {
        "methods": {
            "descriptive_population": "successful Experiment 002 samples",
            "quartiles": "inclusive linear interpolation at zero-based position (n-1)*p",
            "sample_standard_deviation": "n-1 denominator; null when count < 2",
            "missing_values": "excluded per metric; empty summaries have count 0 and null statistics",
            "word_char_length": "number of Unicode code points in the target",
            "subsequent_entropy": "mean over target tokens after the first; null for single-token targets",
            "prefix_groups": "exact stored text, including trailing spaces",
        },
        "overall": summarize(records), "groups": groups,
        "distributions": {
            "single_token_count": token_classes[True], "multi_token_count": token_classes[False],
            "unmeasured_count": token_classes[None],
            "pos_by_affix_count": [
                {field: group[field] for field in ("pos", "affix_count", "sample_count", "measured_count")}
                for group in pos_affixes
            ],
            "distinct_textual_prefix_count": len(prefixes), "repeated_textual_prefixes": repeated,
        },
    }


def compare_nll(samples, reference, experiment):
    comparisons = []
    for sample_id in sorted(sample["sample_id"] for sample in samples):
        left, right = reference.get(sample_id), experiment.get(sample_id)
        left_status = left["status"] if left else "not_attempted"
        right_status = right["status"] if right else "not_attempted"
        comparable = left_status == right_status == "ok"
        metrics = {}
        for field in baseline.METRICS:
            old = left["model_result"][field] if left_status == "ok" else None
            new = right["model_result"][field] if right_status == "ok" else None
            metrics[field] = {"experiment_001": old, "experiment_002": new,
                              "exact_match": old == new if comparable else None}
        comparisons.append({
            "sample_id": sample_id, "experiment_001_status": left_status, "experiment_002_status": right_status,
            "metrics": metrics,
        })
    counts = {
        field: Counter(item["metrics"][field]["exact_match"] for item in comparisons)
        for field in baseline.METRICS
    }
    return {
        "method": "exact equality of decoded values; token_logprobs compared in order",
        "all_samples_match": all(count[True] == len(samples) for count in counts.values()),
        "by_metric": {
            field: {"matched": count[True], "mismatched": count[False], "unavailable": count[None]}
            for field, count in counts.items()
        },
        "samples": comparisons,
    }


def write_text(path, content):
    stream = NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(content)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def analyze(reference_dir, experiment_dir, output_dir):
    reference_dir, experiment_dir, output_dir = (
        path.resolve() for path in (reference_dir, experiment_dir, output_dir)
    )
    for source in (reference_dir, experiment_dir, baseline.DATASET.parent.resolve()):
        if output_dir.is_relative_to(source) or source.is_relative_to(output_dir):
            raise ValueError("Analysis output must be separate from the source experiments and pilot data")
    samples = baseline.preflight()
    reference, reference_check = load_experiment(reference_dir, samples, include_uncertainty=False)
    experiment, experiment_check = load_experiment(experiment_dir, samples, include_uncertainty=True)
    records = prepare_records(samples, experiment)
    descriptive = descriptive_statistics(records)
    descriptive["coverage"] = experiment_check["coverage"]
    comparison = compare_nll(samples, reference, experiment)

    output_dir.mkdir(parents=True, exist_ok=True)
    csv_text = io.StringIO(newline="")
    writer = csv.DictWriter(csv_text, fieldnames=ANALYSIS_FIELDS, lineterminator="\n")
    writer.writeheader()
    for record in records:
        single = record["is_single_token"]
        writer.writerow({**record, "is_single_token": None if single is None else json.dumps(single)})
    csv_path = output_dir / "analysis_dataset.csv"
    statistics_path = output_dir / "descriptive_statistics.json"
    write_text(csv_path, csv_text.getvalue())
    write_text(statistics_path, json.dumps(descriptive, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    validation = {
        "experiment_001": reference_check, "experiment_002": experiment_check, "nll_comparison": comparison,
        "analysis_output_sha256": {path.name: baseline.sha256(path) for path in (csv_path, statistics_path)},
    }
    write_text(output_dir / "validation.json", json.dumps(validation, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    return validation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment-001", type=Path, default=baseline.OUTPUT)
    parser.add_argument("--experiment-002", type=Path, default=baseline.SPRINT2_OUTPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        validation = analyze(args.experiment_001, args.experiment_002, args.output_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Analysis failed: {exc}\n")
    coverage = validation["experiment_002"]["coverage"]
    print(f"{coverage['successful_count']} measured, {coverage['failed_count']} failed, "
          f"{coverage['not_attempted_count']} not attempted. "
          f"All NLL values match: {validation['nll_comparison']['all_samples_match']}.")
    print(args.output_dir.resolve())


if __name__ == "__main__":
    main()
