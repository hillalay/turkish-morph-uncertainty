"""Verified within-family pair differences and family-level bootstrap, offline."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import random
import statistics

if __package__:
    from . import build_controlled_dataset as controlled
    from . import run_controlled_experiment as experiment
else:
    import build_controlled_dataset as controlled
    import run_controlled_experiment as experiment


METRICS = ('word_nll', 'token_normalized_nll', 'mean_token_predictive_entropy',
           'first_token_predictive_entropy', 'mean_subsequent_token_entropy', 'mean_token_target_rank')
STRATA = ('all', 'same_token_count', 'single_single', 'multi_multi', 'mixed_token_count')


def metric_values(result):
    entropy = result['uncertainty']['token_predictive_entropies']
    return {'word_nll': result['word_nll'], 'token_normalized_nll': result['token_normalized_nll'],
            'mean_token_predictive_entropy': result['uncertainty']['mean_token_predictive_entropy'],
            'first_token_predictive_entropy': entropy[0],
            'mean_subsequent_token_entropy': statistics.mean(entropy[1:]) if len(entropy) > 1 else None,
            'mean_token_target_rank': result['uncertainty']['mean_token_target_rank']}


def pair_differences(records, groups, rows):
    controlled.validate_controlled(records, groups)
    by_id = {r['sample']['sample_id']: r for r in records}
    measured = {row['sample_id']: row for row in rows}
    if len(measured) != len(rows) or set(measured) - set(by_id):
        raise ValueError('Duplicate or unknown measurement IDs')
    pairs = []
    for group in groups:
        for contrast in group['contrasts']:
            low_id, high_id = (contrast[key] for key in ('lower_affix_sample_id', 'higher_affix_sample_id'))
            low, high = by_id[low_id], by_id[high_id]
            low_row, high_row = measured.get(low_id), measured.get(high_id)
            status = 'not_attempted' if low_row is None or high_row is None else (
                'measurement_error' if low_row['status'] != 'ok' or high_row['status'] != 'ok' else 'ok')
            low_values = metric_values(low_row['model_result']) if low_row and low_row['status'] == 'ok' else {}
            high_values = metric_values(high_row['model_result']) if high_row and high_row['status'] == 'ok' else {}
            for metric in METRICS:
                left, right = low_values.get(metric), high_values.get(metric)
                metric_status = status
                if status == 'ok' and (left is None or right is None):
                    metric_status = 'undefined_for_single_token'
                if any(value is not None and (not isinstance(value, (int, float)) or not math.isfinite(value)) for value in (left, right)):
                    raise ValueError('Pair metrics must be finite or explicitly undefined')
                pairs.append({
                    'contrast_id': contrast['contrast_id'], 'contrast_type': contrast['contrast_type'],
                    'lemma_family_id': group['lemma_family_id'], 'context_template_id': group['context_template_id'],
                    'comparison_group_id': group['comparison_group_id'], 'pos': group['pos'],
                    'lower_sample_id': low_id, 'higher_sample_id': high_id,
                    'lower_affix_count': low['sample']['affix_count'], 'higher_affix_count': high['sample']['affix_count'],
                    'lower_token_count': low['tokenization']['token_count'], 'higher_token_count': high['tokenization']['token_count'],
                    'metric': metric, 'lower_value': left, 'higher_value': right,
                    'difference': right - left if metric_status == 'ok' else None, 'status': metric_status,
                })
    return pairs


def in_stratum(pair, stratum):
    left, right = pair['lower_token_count'], pair['higher_token_count']
    return {'all': True, 'same_token_count': left == right, 'single_single': left == right == 1,
            'multi_multi': left > 1 and right > 1, 'mixed_token_count': left != right}[stratum]


def percentile(values, probability):
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower, upper = math.floor(position), math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def summarize_pairs(pairs, *, repetitions=5000, seed=20261213):
    if type(repetitions) is not int or repetitions < 1 or type(seed) is not int:
        raise ValueError('Bootstrap repetitions must be positive and seed must be an integer')
    summaries = []
    group_keys = sorted({(row['pos'], row['contrast_type'], row['metric']) for row in pairs})
    for pos, contrast, metric in group_keys:
        for stratum in STRATA:
            selected = [row for row in pairs if (row['pos'], row['contrast_type'], row['metric']) == (pos, contrast, metric)
                        and in_stratum(row, stratum)]
            families = defaultdict(list)
            for row in selected:
                families[row['lemma_family_id']].append(row)
            means, excluded = {}, {}
            for family, observations in sorted(families.items()):
                incomplete = [row['contrast_id'] for row in observations if row['status'] != 'ok']
                if incomplete:
                    excluded[family] = incomplete
                else:
                    means[family] = statistics.mean(row['difference'] for row in observations)
            values = list(means.values())
            interval = None
            if len(values) >= 2:
                # Stable seed per comparison: adding another metric or stratum
                # must not change existing bootstrap draws.
                key = json.dumps([seed, pos, contrast, metric, stratum])
                derived_seed = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], 'big')
                rng = random.Random(derived_seed)
                bootstrap = [statistics.mean(rng.choices(values, k=len(values))) for _ in range(repetitions)]
                interval = [percentile(bootstrap, .025), percentile(bootstrap, .975)]
            summaries.append({
                'pos': pos, 'contrast_type': contrast, 'metric': metric, 'stratum': stratum,
                'planned_pair_count': len(selected), 'pair_status_counts': dict(Counter(row['status'] for row in selected)),
                'planned_family_count': len(families), 'complete_family_count': len(values),
                'family_means': means, 'excluded_incomplete_families': excluded,
                'mean_difference': statistics.mean(values) if values else None,
                'percentile_95_interval': interval,
                'interval_note': 'Insufficient families; no population interval' if len(values) < 2 else
                                 'Few families; descriptive bootstrap is unstable' if len(values) < 10 else
                                 'Family-level bootstrap; observational comparison, not a causal effect',
            })
    return {'method': {'difference_direction': 'higher overt affix count minus lower overt affix count',
                       'aggregation': 'mean across contexts within family, then equal family weights',
                       'missing_policy': 'complete families within each metric/contrast/token stratum; no imputation',
                       'resampling_unit': 'lemma family with all its selected contexts',
                       'bootstrap_repetitions': repetitions, 'seed': seed,
                       'analysis_role': 'planned_defaults' if repetitions == 5000 and seed == 20261213 else 'exploratory_parameter_override',
                       'interval': '2.5/97.5 percentiles, inclusive linear interpolation',
                       'significance_tests': False}, 'summaries': summaries}


def load_verified_run(directory):
    directory = experiment.workspace_path(directory)
    metadata = json.loads((directory / 'metadata.json').read_bytes())
    if metadata.get('status') not in ('ok', 'interrupted', 'error', 'validation_failed'):
        raise ValueError('Analysis requires a finished experiment journal')
    if not metadata.get('reference_controls_passed'):
        raise ValueError('Historical reference controls did not pass; no eligible main experiment')
    inputs = experiment.workspace_path(metadata['config']['dataset_dir'])
    hashes = experiment.input_hashes(inputs)
    if (metadata['config']['dataset_release']['status'] != 'frozen'
            or experiment.record_sha256(hashes) != metadata['config']['dataset_release']['manifest_sha256']
            or hashes != metadata['readiness']['input_sha256']):
        raise ValueError('Frozen input manifest differs from the measured inputs')
    names = ('results.jsonl', 'results.csv', 'reference_controls.jsonl')
    if any(controlled.sha256(directory / name) != metadata['output_sha256'].get(name) for name in names):
        raise ValueError('Experiment output SHA-256 differs from metadata')
    records = controlled.read_jsonl(inputs / 'dataset.jsonl')
    groups = json.loads((inputs / 'groups.json').read_bytes())
    controlled.validate_controlled(records, groups)
    controlled.validate_review(records, groups, json.loads((inputs / 'review.json').read_bytes()), require_approved=True)
    rows = controlled.read_jsonl(directory / 'results.jsonl')
    if experiment.read_csv_rows(directory / 'results.csv') != rows:
        raise ValueError('Experiment CSV and JSONL disagree')
    identity = metadata['result_config']['evaluation_config_id']
    coverage = experiment.validate_rows(rows, records, identity)
    if coverage != metadata.get('coverage'):
        raise ValueError('Persisted result coverage differs from experiment metadata')
    controls = controlled.read_jsonl(directory / 'reference_controls.jsonl')
    expected = experiment.baseline.preflight()[:4]
    if len(controls) != 4 or [row['sample_id'] for row in controls] != [row['sample_id'] for row in expected]:
        raise ValueError('Historical controls must match all four original sample IDs')
    for row, sample in zip(controls, expected):
        if any(row.get(key) != value for key, value in sample.items()):
            raise ValueError('Historical control input differs from the original pilot')
        experiment.validate_result_records([row['model_result']], [sample])
        if row['model_result']['evaluation_config_id'] != identity:
            raise ValueError('Historical control result identity differs from main results')
    if not all(row['pass'] for row in experiment.baseline.compare_references(controls)):
        raise ValueError('Persisted historical controls do not pass their original tolerance')
    return records, groups, rows, metadata, coverage


def write_csv(path, rows):
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ['no_records'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def plot_summary(output, report):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    selected = [r for r in report['summaries'] if r['stratum'] == 'all' and r['metric'] in
                ('word_nll', 'token_normalized_nll', 'mean_token_predictive_entropy')]
    figures = []
    for metric in ('word_nll', 'token_normalized_nll', 'mean_token_predictive_entropy'):
        rows = [r for r in selected if r['metric'] == metric]
        fig, ax = plt.subplots(figsize=(9, 5), layout='constrained')
        for index, row in enumerate(rows):
            mean, interval = row['mean_difference'], row['percentile_95_interval']
            if mean is not None:
                ax.plot(mean, index, 'o', color='#17678D')
                if interval is not None:
                    ax.hlines(index, *interval, color='#17678D')
        ax.set_yticks(range(len(rows)), [f"{r['pos']} / {r['contrast_type']} (roots={r['complete_family_count']})" for r in rows])
        ax.axvline(0, color='gray', linestyle='--')
        ax.set_xlabel(f'{metric}: higher-affix minus lower-affix; family mean and 95% interval')
        for extension in ('png', 'svg'):
            name = f'paired_{metric}.{extension}'
            if extension == 'svg':
                buffer = io.StringIO()
                fig.savefig(buffer, format='svg')
                (output / name).write_text(buffer.getvalue(), encoding='utf-8', newline='\n')
            else:
                fig.savefig(output / name, dpi=180)
            figures.append(name)
        plt.close(fig)
    return figures


def analyze(directory, output, *, repetitions=5000, seed=20261213, figures=True):
    output = experiment.workspace_path(output)
    records, groups, rows, metadata, coverage = load_verified_run(directory)
    for source in (experiment.workspace_path(directory), experiment.workspace_path(metadata['config']['dataset_dir'])):
        if output.is_relative_to(source) or source.is_relative_to(output):
            raise ValueError('Analysis output must be separate from source experiment and data')
    pairs = pair_differences(records, groups, rows)
    report = summarize_pairs(pairs, repetitions=repetitions, seed=seed)
    report['measurement_coverage'] = coverage
    report['source_experiment_status'] = metadata['status']
    output.mkdir(parents=True, exist_ok=False)
    write_csv(output / 'pair_differences.csv', pairs)
    (output / 'paired_summary.json').write_text(controlled.json_text(report), encoding='utf-8', newline='\n')
    produced = ['pair_differences.csv', 'paired_summary.json']
    if figures:
        produced.extend(plot_summary(output, report))
    provenance = {'source_experiment': str(experiment.workspace_path(directory).relative_to(experiment.ROOT)),
                  'analysis_source_sha256': controlled.sha256(Path(__file__)),
                  'experiment_metadata_sha256': controlled.sha256(experiment.workspace_path(directory) / 'metadata.json'),
                  'frozen_manifest_sha256': metadata['config']['dataset_release']['manifest_sha256'],
                  'analysis_method': report['method'], 'model_inference_performed': False,
                  'output_sha256': {name: controlled.sha256(output / name) for name in produced}}
    (output / 'analysis_metadata.json').write_text(controlled.json_text(provenance), encoding='utf-8', newline='\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--bootstrap-repetitions', type=int, default=5000)
    parser.add_argument('--seed', type=int, default=20261213)
    parser.add_argument('--no-figures', action='store_true')
    args = parser.parse_args()
    try:
        report = analyze(args.experiment_dir, args.output_dir, repetitions=args.bootstrap_repetitions,
                         seed=args.seed, figures=not args.no_figures)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'Controlled analysis failed: {exc}\n')
    print(controlled.json_text(report['measurement_coverage']))


if __name__ == '__main__':
    main()
