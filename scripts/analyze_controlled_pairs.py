"""Verified within-family pair differences and family-level bootstrap, offline."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import statistics

if __package__:
    from . import paired_analysis as shared
    from . import build_controlled_dataset as controlled
    from . import run_controlled_experiment as experiment
else:
    import paired_analysis as shared
    import build_controlled_dataset as controlled
    import run_controlled_experiment as experiment


METRICS = shared.METRICS
metric_values = shared.metric_values
plot_summary = shared.paired_plots.plot_summary
STRATA = ('all', 'same_token_count', 'single_single', 'multi_multi', 'mixed_token_count')


CANDIDATE = controlled.ROOT / 'data/main/controlled_v2_dukkan_koy_revision'


def load_inputs(inputs):
    records = controlled.read_jsonl(inputs / 'dataset.jsonl')
    groups = json.loads((inputs / 'groups.json').read_bytes())
    controlled.validate_controlled(records, groups)
    controlled.validate_review(records, groups, json.loads((inputs / 'review.json').read_bytes()), require_approved=True)
    return records, groups


def design_pairs(records, groups):
    controlled.validate_controlled(records, groups)
    by_id = {r['sample']['sample_id']: r for r in records}
    return [dict(contrast_id=c['contrast_id'], contrast_type=c['contrast_type'],
                 lemma_family_id=g['lemma_family_id'], context_template_id=g['context_template_id'],
                 comparison_group_id=g['comparison_group_id'], pos=g['pos'],
                 **shared.pair_fields(by_id[c['lower_affix_sample_id']], by_id[c['higher_affix_sample_id']]))
            for g in groups for c in g['contrasts']]


def pair_differences(records, groups, rows):
    return shared.metric_rows(design_pairs(records, groups), rows)


def analyze_design(output, *, figures=True):
    hashes = experiment.input_hashes(CANDIDATE)
    metadata = json.loads((CANDIDATE / 'metadata.json').read_bytes())
    if metadata['output_sha256'] != {k: v for k, v in hashes.items() if k not in ('metadata.json', 'review.json')}:
        raise ValueError('Core release SHA-256 mismatch')
    records, groups = load_inputs(CANDIDATE)
    return shared.export(output, CANDIDATE, records, design_pairs(records, groups), {},
                         unit='lemma_family_id', source=__file__, hashes=hashes, figures=figures)


def in_stratum(pair, stratum):
    left, right = pair['lower_token_count'], pair['higher_token_count']
    return {'all': True, 'same_token_count': left == right, 'single_single': left == right == 1,
            'multi_multi': left > 1 and right > 1, 'mixed_token_count': left != right}[stratum]


def summarize_pairs(pairs, *, repetitions=5000, seed=20261213):
    if type(repetitions) is not int or repetitions < 1 or type(seed) is not int:
        raise ValueError('Bootstrap repetitions must be positive and seed must be an integer')
    if any('matched_pair_id' in row or 'lemma_family_id' not in row for row in pairs):
        raise ValueError('Core analysis requires within-family contrasts')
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
                interval = [shared.percentile(bootstrap, .025), shared.percentile(bootstrap, .975)]
            summaries.append({
                'pos': pos, 'contrast_type': contrast, 'metric': metric, 'stratum': stratum,
                'planned_pair_count': len(selected), 'pair_status_counts': dict(Counter(row['status'] for row in selected)),
                'planned_family_count': len(families), 'complete_family_count': len(values),
                'descriptive': shared.descriptive(values),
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
                       'protocol_status': 'proposed', 'significance_tests': False}, 'summaries': summaries}


def load_verified_run(directory):
    return shared.verified_run(directory, experiment.input_hashes, load_inputs)


def analyze(directory, output, *, repetitions=5000, seed=20261213, figures=True):
    records, groups, rows, metadata, coverage = load_verified_run(directory)
    design = design_pairs(records, groups)
    pairs = shared.metric_rows(design, rows)
    report = summarize_pairs(pairs, repetitions=repetitions, seed=seed)
    report['measurement_coverage'] = coverage
    dataset = experiment.workspace_path(metadata['config']['dataset_dir'])
    return shared.export(output, dataset, records, design, report, unit='lemma_family_id', source=__file__,
                         hashes=metadata['readiness']['input_sha256'], figures=figures,
                         directory=directory, metadata=metadata, pairs=pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--experiment-dir', type=Path)
    mode.add_argument('--design-only', action='store_true')
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--bootstrap-repetitions', type=int, default=5000)
    parser.add_argument('--seed', type=int, default=20261213)
    parser.add_argument('--no-figures', action='store_true')
    args = parser.parse_args()
    try:
        if args.design_only:
            print(controlled.json_text(analyze_design(args.output_dir, figures=not args.no_figures)['design']))
            return
        report = analyze(args.experiment_dir, args.output_dir, repetitions=args.bootstrap_repetitions,
                         seed=args.seed, figures=not args.no_figures)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'Controlled analysis failed: {exc}\n')
    print(controlled.json_text(report['measurement_coverage']))


if __name__ == '__main__':
    main()
