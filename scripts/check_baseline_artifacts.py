"""Audit the archived 40-sample baseline without loading model weights."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_morphology_baseline import compare_references, read_results_csv, summaries
from scripts.validate_dataset import read_jsonl, validate_dataset_records, validate_result_records
from turkish_llm_morphology.morphology.dataset import read_csv, record_sha256, validate_manual_review


def audit() -> dict:
    experiment = ROOT / 'experiments/experiment_001_nafie_morphology'
    metadata = json.loads((experiment / 'metadata.json').read_text(encoding='utf-8'))
    dataset = read_jsonl(ROOT / 'data/pilot/morphology_pilot_dataset.jsonl')
    review = json.loads((ROOT / 'data/pilot/morphology_pilot_review.json').read_text(encoding='utf-8'))
    rows = read_jsonl(experiment / 'results.jsonl')
    validate_dataset_records(dataset)
    validate_manual_review(dataset, review)
    validate_result_records([row['model_result'] for row in rows], dataset)
    by_id = {sample['sample_id']: sample for sample in dataset}
    files = []
    for group in ('input_sha256', 'source_sha256', 'output_sha256'):
        for name, expected in metadata[group].items():
            relative = Path(name.replace('\\', '/'))
            path = experiment / relative if group == 'output_sha256' else ROOT / relative
            content = path.read_bytes()
            actual = hashlib.sha256(content).hexdigest()
            normalized = hashlib.sha256(content.replace(b'\r\n', b'\n')).hexdigest()
            files.append({
                'group': group, 'path': path.relative_to(ROOT).as_posix(),
                'expected_sha256': expected, 'actual_sha256': actual,
                'exact_hash_match': actual == expected,
                'hash_matches_after_lf_normalization': normalized == expected,
            })

    recomputed = summaries(rows)
    statistics_match = True
    for group, stats in recomputed.items():
        entries = [(None, stats)] if group == 'overall' else list(stats.items())
        for subgroup, fields in entries:
            original = metadata['statistics'][group] if subgroup is None else metadata['statistics'][group][subgroup]
            for key, value in fields.items():
                expected = original[key]
                statistics_match &= (value is expected if value is None or expected is None
                                     else math.isclose(value, expected, rel_tol=1e-12, abs_tol=1e-12))

    references = compare_references(rows)
    checks = {
        'all_40_ids_present_once': len(dataset) == len(rows) == len(by_id) == 40
        and len({row['sample_id'] for row in rows}) == 40
        and {row['sample_id'] for row in rows} == set(by_id),
        'all_statuses_ok': all(row['status'] == 'ok' and row['model_result']['status'] == 'ok' for row in rows),
        'all_sample_hashes_match': all(row['sample_sha256'] == record_sha256(by_id[row['sample_id']]) for row in rows),
        'retained_dataset_fields_match': all(all(row[key] == value for key, value in by_id[row['sample_id']].items()) for row in rows),
        'dataset_csv_roundtrip': read_csv(ROOT / 'data/pilot/pilot_dataset.csv') == dataset,
        'experiment_csv_roundtrip': read_results_csv(experiment / 'results.csv') == rows,
        'all_79_alternatives_preserved': sum(len(row['morphological_analyses']) for row in rows) == 79,
        'recomputed_statistics_match': bool(statistics_match),
        'all_reference_comparisons_pass': bool(references) and all(entry['pass'] for entry in references),
        'archived_hashes_match_exactly_or_after_lf_normalization': all(
            entry['exact_hash_match'] or entry['hash_matches_after_lf_normalization'] for entry in files),
    }
    return {
        'checked_at_utc': datetime.now(timezone.utc).isoformat(),
        'measurement_kind': 'archived_artifact_audit_not_model_inference',
        'status': 'ok' if all(checks.values()) else 'error',
        'sample_count': len(dataset), 'result_count': len(rows),
        'pos_counts': dict(Counter(sample['pos'] for sample in dataset)),
        'affix_counts': dict(Counter(sample['affix_count'] for sample in dataset)),
        'checks': checks, 'reference_comparisons': references,
        'all_historical_hashes_match_exactly': all(entry['exact_hash_match'] for entry in files),
        'historical_file_hashes': files,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=ROOT / '.cache/baseline_artifact_audit.json')
    args = parser.parse_args()
    report = audit()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8')
    exact = sum(entry['exact_hash_match'] for entry in report['historical_file_hashes'])
    print(f"Artifact audit: {report['status']}; {report['sample_count']} samples, {report['result_count']} results")
    print(f"Historical byte hashes: {exact}/{len(report['historical_file_hashes'])} exact; see report for newline differences")
    print(f'Report: {args.report}')
    raise SystemExit(0 if report['status'] == 'ok' else 1)


if __name__ == '__main__':
    main()
