"""Offline cross-lemma comparisons for the separately reviewed length-matched cohort."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import statistics

if __package__:
    from . import build_length_matched_supplement as supplement
    from . import paired_analysis as shared
else:
    import build_length_matched_supplement as supplement
    import paired_analysis as shared

controlled = shared.controlled
experiment = shared.experiment
RELEASE_FILES = ('dataset.jsonl', 'matched_pairs.json', 'analyses.jsonl', 'review.json',
                 'summary.json', 'review_packet.md', 'metadata.json')
SUPPORT = (Path(supplement.__file__).resolve(), supplement.PLAN, supplement.DECISION, supplement.SCHEMA)


def input_hashes(directory):
    hashes = {name: controlled.sha256(directory / name) for name in RELEASE_FILES}
    if hashes != json.loads((directory / 'sha256.json').read_bytes()):
        raise ValueError('Supplementary release SHA-256 mismatch')
    hashes['sha256.json'] = controlled.sha256(directory / 'sha256.json')
    return hashes


def load_inputs(directory):
    records = controlled.read_jsonl(directory / 'dataset.jsonl')
    for record in records:
        if not supplement.validator().is_valid(record):
            raise ValueError('Invalid supplementary sample schema')
    manifest = json.loads((directory / 'matched_pairs.json').read_bytes())
    review = json.loads((directory / 'review.json').read_bytes())
    expected = supplement.apply_decision(
        json.loads(supplement.PLAN.read_bytes()), records, controlled.read_jsonl(directory / 'analyses.jsonl'),
        supplement.comparison_manifest(records), json.loads(supplement.DECISION.read_bytes()))
    if (manifest, review) != expected:
        raise ValueError('Manifest or human review differs from the approved supplementary release')
    return records, manifest


def design_pairs(records, manifest):
    """Resolve the actual manifest by ID. Check both forms against both planned contexts."""
    by_id = {r['sample']['sample_id']: r for r in records}
    seeds, designs = supplement.plan_seeds(json.loads(supplement.PLAN.read_bytes()))
    if len(records) != len(by_id) or set(by_id) != set(designs):
        raise ValueError('Incomplete or duplicate supplementary samples')
    for seed in seeds:
        sid = seed['sample_id']
        record = by_id[sid]
        if (record.get('cohort_id') != supplement.COHORT
                or any(record['design'][key] != value for key, value in designs[sid].items())
                or any(record['sample'][k] != seed[k] for k in ('lemma', 'target', 'prefix', 'pos'))):
            raise ValueError(f'{sid}: wrong cohort, repeated or changed lemma, form or context')
    expected = supplement.comparison_manifest([by_id[s['sample_id']] for s in seeds])
    if sorted(manifest, key=lambda r: r['comparison_id']) != [dict(r, human_review_status='approved') for r in expected]:
        raise ValueError('Incomplete, unapproved or inconsistent matched contexts')
    pairs = []
    for row in sorted(manifest, key=lambda r: r['comparison_id']):
        fields = shared.pair_fields(by_id[row['lower_sample_id']], by_id[row['higher_sample_id']])
        pairs.append({**row, **fields, 'contrast_id': row['comparison_id']})
    return pairs


def pair_differences(records, manifest, rows):
    return shared.metric_rows(design_pairs(records, manifest), rows)


def matched_interval(pair_means, *, repetitions, seed, confidence):
    """Resample IDs with replacement. Each stored mean carries both contexts together."""
    if (type(repetitions) is not int or repetitions < 1 or type(seed) is not int
            or type(confidence) not in (int, float) or not 0 < confidence < 1):
        raise ValueError('Invalid bootstrap settings')
    if len(pair_means) < 2:
        return None
    ids = sorted(pair_means)
    rng = random.Random(seed)
    draws = [statistics.fmean(pair_means[key] for key in rng.choices(ids, k=len(ids)))
             for _ in range(repetitions)]
    tail = (1 - confidence) / 2
    return [shared.percentile(draws, tail), shared.percentile(draws, 1 - tail)]


def summarize_pairs(pairs, *, repetitions=5000, seed=20261213, confidence=.95):
    groups = defaultdict(dict)
    for row in pairs:
        pid = row.get('matched_pair_id')
        if (row.get('cohort_id') != supplement.COHORT or pid not in supplement.PAIR_POS
                or supplement.PAIR_POS[pid] != row['pos'] or row['contrast_type'] != supplement.CONTRAST[row['pos']]
                or row['metric'] not in shared.METRICS):
            raise ValueError('Unexpected supplementary cohort, POS or metric')
        cid = row['comparison_id']
        contexts = groups[pid, row['metric']]
        if cid not in (pid + '-a', pid + '-b') or cid in contexts:
            raise ValueError('Unknown or duplicate matched context')
        contexts[cid] = row

    summaries = []
    for pos, contrast in supplement.CONTRAST.items():
        planned = [pid for pid, label in supplement.PAIR_POS.items() if label == pos]
        for metric in shared.METRICS:
            means, excluded, status = {}, {}, Counter()
            for pid in planned:
                contexts = groups[pid, metric]
                missing = {}
                for cid in (pid + '-a', pid + '-b'):
                    state = contexts[cid]['status'] if cid in contexts else 'missing_context'
                    status[state] += 1
                    if state != 'ok':
                        missing[cid] = state
                if missing:
                    excluded[pid] = missing
                else:
                    means[pid] = statistics.mean(r['difference'] for r in contexts.values())
            interval = matched_interval(means, repetitions=repetitions, seed=seed, confidence=confidence)
            summaries.append(dict(pos=pos, contrast_type=contrast, metric=metric,
                                  planned_pair_count=len(planned), complete_pair_count=len(means),
                                  context_status_counts=dict(status), excluded_incomplete_pairs=excluded,
                                  pair_means=means, descriptive=shared.descriptive(list(means.values())),
                                  mean_difference=statistics.mean(means.values()) if means else None,
                                  percentile_interval=interval))
    method = dict(protocol_status='proposed', difference_direction='higher-affix target minus lower-affix target',
                  resampling_unit='complete matched lemma pair with both contexts',
                  aggregation='mean of two context differences, equal pair weights within POS',
                  missing_policy='exclude incomplete pairs per metric, no imputation',
                  bootstrap_repetitions=repetitions, seed=seed, confidence=confidence,
                  interval='central percentiles with linear interpolation, null below two pairs',
                  analysis_role='proposed_defaults' if (repetitions, seed, confidence) == (5000, 20261213, .95)
                  else 'exploratory_parameter_override', significance_tests=False)
    return dict(method=method, summaries=summaries)


def analyze(directory, output, *, repetitions=5000, seed=20261213, confidence=.95, figures=True):
    if directory is None:
        dataset = supplement.OUTPUT
        hashes = input_hashes(dataset)
        records, manifest = load_inputs(dataset)
        design = design_pairs(records, manifest)
        report, pairs, metadata = {}, None, None
    else:
        records, manifest, rows, metadata, coverage = shared.verified_run(directory, input_hashes, load_inputs)
        dataset = experiment.workspace_path(metadata['config']['dataset_dir'])
        hashes = metadata['readiness']['input_sha256']
        design = design_pairs(records, manifest)
        pairs = shared.metric_rows(design, rows)
        report = summarize_pairs(pairs, repetitions=repetitions, seed=seed, confidence=confidence)
        report['measurement_coverage'] = coverage
    return shared.export(output, dataset, records, design, report, unit='matched_pair_id', source=__file__,
                         hashes=hashes, figures=figures, directory=directory, metadata=metadata,
                         pairs=pairs, extra_inputs=SUPPORT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--design-only', action='store_true')
    mode.add_argument('--experiment-dir', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--bootstrap-repetitions', type=int, default=5000)
    parser.add_argument('--seed', type=int, default=20261213)
    parser.add_argument('--confidence', type=float, default=.95)
    parser.add_argument('--no-figures', action='store_true')
    args = parser.parse_args()
    try:
        report = analyze(args.experiment_dir, args.output_dir, repetitions=args.bootstrap_repetitions,
                         seed=args.seed, confidence=args.confidence, figures=not args.no_figures)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'Supplementary analysis failed: {exc}\n')
    print(controlled.json_text(report['design'] if args.design_only else report['measurement_coverage']))


if __name__ == '__main__':
    main()
