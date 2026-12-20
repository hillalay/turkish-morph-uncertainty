"""Shared descriptors and evidence checks. Estimation belongs to each cohort."""

from __future__ import annotations

from collections import Counter
import csv
import json
import math
from pathlib import Path
import platform
import statistics
import unicodedata

if __package__:
    from . import build_controlled_dataset as controlled
    from . import run_controlled_experiment as experiment
    from . import paired_plots
else:
    import build_controlled_dataset as controlled
    import run_controlled_experiment as experiment
    import paired_plots


def character_length(target):
    """The linguistic target excludes the separator in the measured token span."""
    return len(unicodedata.normalize('NFC', target))


def describe_target(record):
    sample, tokens = record['sample'], record['tokenization']
    length = character_length(sample['target'])
    start = len(sample['prefix'])
    spans = tokens['alignment']['target_token_char_spans']
    if (length != record['design']['word_char_length'] or len(spans) != tokens['token_count']
            or spans[0][0] != start - 1 or spans[-1][1] != start + length
            or any(a[1] != b[0] for a, b in zip(spans, spans[1:]))):
        raise ValueError('Invalid target length or token boundaries')
    cuts = [end - start for _, end in spans[:-1]]
    if 'internal_token_boundary' in record['design'] and cuts != [record['design']['internal_token_boundary']]:
        raise ValueError('Internal boundary differs from alignment')
    return dict(sample_id=sample['sample_id'], lemma=sample['lemma'], target=sample['target'],
                affix_count=sample['affix_count'], char_length=length,
                token_count=tokens['token_count'], internal_boundaries=cuts)


def pair_fields(lower, higher):
    if (lower['sample']['prefix'] != higher['sample']['prefix']
            or lower['tokenization']['prefix_token_ids'] != higher['tokenization']['prefix_token_ids']):
        raise ValueError('Compared forms require the same conditioning prefix')
    left, right = describe_target(lower), describe_target(higher)
    fields = {f'{role}_{name}': value for role, side in [('lower', left), ('higher', right)]
              for name, value in side.items()}
    for key in ('char_length', 'token_count', 'affix_count'):
        fields[key + '_difference'] = right[key] - left[key]
    a, b = left['internal_boundaries'], right['internal_boundaries']
    return dict(fields, character_length_match=left['char_length'] == right['char_length'],
                token_count_match=left['token_count'] == right['token_count'],
                joint_match=left['char_length'] == right['char_length'] and left['token_count'] == right['token_count'],
                internal_token_boundary_match=(a == b if a or b else None),
                affix_transition=f"{left['affix_count']}->{right['affix_count']}",
                token_transition=f"{left['token_count']}->{right['token_count']}")


def descriptive(values):
    return dict(count=len(values), minimum=min(values), maximum=max(values),
                mean=statistics.mean(values), median=statistics.median(values),
                sample_sd=statistics.stdev(values) if len(values) > 1 else None) if values else {'count': 0}


def design_summary(records, pairs, unit):
    """One record per directed comparison before expanding into metrics."""
    if len({row['contrast_id'] for row in pairs}) != len(pairs):
        raise ValueError('Duplicate contrast ID in design')

    def coverage(rows):
        return dict(contrasts=len(rows), distinct_units=len({row[unit] for row in rows}),
                    character_length_matches=sum(r['character_length_match'] for r in rows),
                    token_count_matches=sum(r['token_count_match'] for r in rows),
                    joint_matches=sum(r['joint_match'] for r in rows),
                    higher_longer=sum(r['char_length_difference'] > 0 for r in rows),
                    internal_boundaries=dict(Counter({True: 'same', False: 'different', None: 'neither'}[
                        r['internal_token_boundary_match']] for r in rows)))

    def breakdown(key):
        return {str(value): coverage([r for r in pairs if r[key] == value])
                for value in sorted({r[key] for r in pairs})}

    targets = [describe_target(record) for record in records]
    joint = Counter((r['char_length_difference'], r['token_count_difference']) for r in pairs)
    return dict(sample_count=len(records), independent_unit=unit, **coverage(pairs),
                **{'by_' + k: breakdown(k) for k in ('pos', 'contrast_type', 'affix_transition',
                                                      'char_length_difference', 'token_count_difference', 'token_transition')},
                matches={k: coverage([r for r in pairs if r[k]]) for k in
                         ('character_length_match', 'token_count_match', 'joint_match', 'internal_token_boundary_match')},
                joint_differences=[dict(char_length_difference=x, token_count_difference=y, contrasts=n)
                                   for (x, y), n in sorted(joint.items())],
                target_statistics={key: descriptive([r[key] for r in targets])
                                   for key in ('affix_count', 'char_length', 'token_count')},
                difference_statistics={key: descriptive([r[key] for r in pairs])
                                       for key in ('affix_count_difference', 'char_length_difference', 'token_count_difference')})


def metric_rows(design, rows):
    measured = {row['sample_id']: row for row in rows}
    ids = {row[role + '_sample_id'] for row in design for role in ('lower', 'higher')}
    if len(measured) != len(rows) or set(measured) - ids:
        raise ValueError('Duplicate or unknown measurement IDs')
    pairs = []
    for comparison in design:
        sides = [measured.get(comparison[role + '_sample_id']) for role in ('lower', 'higher')]
        statuses = [row['status'] if row else 'not_attempted' for row in sides]
        values = [metric_values(row['model_result']) if row and row['status'] == 'ok' else {} for row in sides]
        for metric in METRICS:
            left, right = (v.get(metric) for v in values)
            if any(v is not None and (type(v) not in (int, float) or not math.isfinite(v)) for v in (left, right)):
                raise ValueError('Pair metrics must be finite or explicitly undefined')
            if 'not_attempted' in statuses:
                status = 'not_attempted'
            elif statuses != ['ok', 'ok']:
                status = 'measurement_error'
            elif left is None or right is None:
                status = 'undefined_for_single_token'
            else:
                status = 'ok'
            pairs.append(dict(comparison, metric=metric, lower_value=left, higher_value=right,
                              difference=right - left if status == 'ok' else None, status=status,
                              lower_status=statuses[0], higher_status=statuses[1]))
    return pairs


def entropy_diagnostic(pairs):
    first = [r for r in pairs if r['metric'] == 'first_token_predictive_entropy']
    deltas = {r['contrast_id']: r['difference'] for r in first if r['status'] == 'ok'}
    return dict(expected_first_token_difference=0, compared=len(deltas), unavailable=len(first) - len(deltas),
                nonzero_differences={key: value for key, value in deltas.items() if value != 0},
                max_absolute_difference=max(map(abs, deltas.values()), default=None))


METRICS = ('word_nll', 'token_normalized_nll', 'mean_token_predictive_entropy',
           'first_token_predictive_entropy', 'mean_subsequent_token_entropy', 'mean_token_target_rank')


def metric_values(result):
    entropy = result['uncertainty']['token_predictive_entropies']
    return {'word_nll': result['word_nll'], 'token_normalized_nll': result['token_normalized_nll'],
            'mean_token_predictive_entropy': result['uncertainty']['mean_token_predictive_entropy'],
            'first_token_predictive_entropy': entropy[0],
            'mean_subsequent_token_entropy': statistics.mean(entropy[1:]) if len(entropy) > 1 else None,
            'mean_token_target_rank': result['uncertainty']['mean_token_target_rank']}


def percentile(values, probability):
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower, upper = math.floor(position), math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


RESULT_FILES = ('results.jsonl', 'results.csv', 'reference_controls.jsonl')


def verified_run(directory, input_hashes, load_inputs):
    directory = experiment.workspace_path(directory)
    metadata = json.loads((directory / 'metadata.json').read_bytes())
    if metadata.get('status') not in ('ok', 'interrupted', 'error', 'validation_failed'):
        raise ValueError('Analysis requires a finished experiment journal')
    if not metadata.get('reference_controls_passed'):
        raise ValueError('Historical reference controls did not pass; no eligible main experiment')
    inputs = experiment.workspace_path(metadata['config']['dataset_dir'])
    hashes = input_hashes(inputs)
    if (metadata['config']['dataset_release']['status'] != 'frozen'
            or experiment.record_sha256(hashes) != metadata['config']['dataset_release']['manifest_sha256']
            or hashes != metadata['readiness']['input_sha256']):
        raise ValueError('Frozen input manifest differs from the measured inputs')
    if any(controlled.sha256(directory / name) != metadata['output_sha256'].get(name) for name in RESULT_FILES):
        raise ValueError('Experiment output SHA-256 differs from metadata')
    records, groups = load_inputs(inputs)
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


def export(output, dataset, records, design, report, *, unit, source, hashes, figures,
           directory=None, metadata=None, pairs=None, extra_inputs=()):
    output = experiment.workspace_path(output)
    inputs = [dataset]
    if directory is not None:
        run = experiment.workspace_path(directory)
        inputs.append(run)
    if any(output.is_relative_to(path) or path.is_relative_to(output) for path in inputs):
        raise ValueError('Analysis output must be separate from source experiment and data')
    if output.is_relative_to(experiment.ROOT / 'data'):
        raise ValueError('Keep analysis out of dataset directories')
    cohort = records[0].get('cohort_id', dataset.name)
    report.update(cohort_id=cohort, mode='design_only' if metadata is None else 'measured',
                  design=design_summary(records, design, unit))
    paths = [Path(source).resolve(), Path(__file__).resolve(), Path(paired_plots.__file__).resolve(),
             Path(experiment.__file__).resolve(), Path(controlled.__file__).resolve(), *extra_inputs]
    provenance = dict(cohort_id=cohort, mode=report['mode'], model_inference_performed=False,
                      analysis_source_sha256=controlled.sha256(Path(source)), input_sha256=hashes,
                      dataset_dir=dataset.relative_to(experiment.ROOT).as_posix(),
                      supporting_sha256={p.relative_to(experiment.ROOT).as_posix(): controlled.sha256(p) for p in paths})
    provenance['python_version'] = platform.python_version()
    if figures:
        import matplotlib
        provenance['matplotlib_version'] = matplotlib.__version__
    if metadata is not None:
        report['source_experiment_status'] = metadata['status']
        report['shared_prefix_entropy'] = entropy_diagnostic(pairs)
        provenance.update(source_experiment=run.relative_to(experiment.ROOT).as_posix(),
                          experiment_metadata_sha256=controlled.sha256(run / 'metadata.json'),
                          experiment_input_sha256={name: metadata['output_sha256'][name] for name in RESULT_FILES},
                          frozen_manifest_sha256=metadata['config']['dataset_release']['manifest_sha256'],
                          analysis_method=report['method'])
    output.mkdir(parents=True, exist_ok=False)
    write_csv(output / 'design_pairs.csv', design)
    if pairs is not None:
        write_csv(output / 'pair_differences.csv', pairs)
    (output / 'paired_summary.json').write_text(controlled.json_text(report), encoding='utf-8', newline='\n')
    if figures:
        paired_plots.design_figures(output, records, design, unit)
        if metadata is not None:
            paired_plots.measured_figures(output, report, unit)
    provenance['output_sha256'] = {p.name: controlled.sha256(p) for p in sorted(output.iterdir())}
    (output / 'analysis_metadata.json').write_text(controlled.json_text(provenance), encoding='utf-8', newline='\n')
    return report
