"""Offline, descriptive-only report for the exact E6a run_001 archive."""

import argparse
from collections import Counter, defaultdict
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
from statistics import mean, median, stdev

if __package__:
    from . import analyze_controlled_pairs as core, experiment_v07 as engine, core_descriptive_report as report
else:
    import analyze_controlled_pairs as core
    import experiment_v07 as engine
    import core_descriptive_report as report

ROOT = engine.ROOT
RUN = ROOT / 'experiments/experiment_003_controlled_morphology/run_001'
OUTPUT = ROOT / 'results/analysis/experiment_003_controlled_morphology/run_001_descriptive'
FROZEN = engine.RELEASES / 'core' / 'inputs'
METRICS = core.METRICS
FAMILY = ('pos', 'lemma_family_id', 'lemma')
GROUP = (*FAMILY, 'comparison_group_id', 'context_template_id')
TYPES = ('pos', 'contrast_type', 'affix_transition')
RUN_METADATA_SHA256 = 'e0d9c198bdf198e094e57a593ef19adeb022e11d5ec9d8206ffe90b649d9c1e0'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def bucket(rows, keys):
    parts = defaultdict(list)
    for row in rows:
        parts[tuple(row[k] for k in keys)].append(row)
    return parts


def source_hashes():
    paths = [*FROZEN.iterdir(), FROZEN.parent / 'manifest.json', *RUN.iterdir(),
             ROOT / 'configs/core_experiment.v0.7.json', ROOT / 'docs/research_protocol_v0.7.md']
    return {p.relative_to(ROOT).as_posix(): engine.sha256(p) for p in sorted(paths)}


def load_verified():
    require(engine.sha256(RUN / 'metadata.json') == RUN_METADATA_SHA256, 'Unexpected run_001 metadata')
    release = engine.verify_inputs('core')
    records, groups, rows, meta, coverage = core.load_verified_run(RUN)
    cfg, ready = meta['config'], meta['readiness']
    protocol = cfg['protocol']
    lf = (ROOT / protocol['path']).read_bytes().replace(b'\r\n', b'\n')
    require(hashlib.sha256(lf).hexdigest() == protocol['document_sha256'], 'Protocol LF digest mismatch')
    engine.verify_unchanged((cfg, records, ready))
    require(meta['status'] == 'ok' and coverage['successful_count'] == 240
            and ready['release_id'] == release['release_id']
            and ready['manifest_sha256'] == release['manifest_sha256']
            and ready['manifest_file_sha256'] == engine.RELEASE_HASHES['core']
            and meta['experiment_id'] == cfg['experiment_id']
            and json.loads((ROOT / ready['config_path']).read_bytes()) == cfg, 'Run identity or coverage mismatch')
    require(len(groups) == 60 and len({g['lemma_family_id'] for g in groups}) == 30, 'Incomplete design')
    controls = core.controlled.read_jsonl(RUN / 'reference_controls.jsonl')
    require(core.experiment.baseline.compare_references(controls) == meta['reference_comparisons'],
            'Reference comparisons differ from the run metadata')
    # Older Windows checkouts can contain CRLF in the measured Python sources.
    # Report the distinction and accept only exact or line-ending-equivalent source code.
    endings = []
    for name, expected in meta['source_sha256'].items():
        raw = (ROOT / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            lf = raw.replace(b'\r\n', b'\n')
            require(expected in {hashlib.sha256(b).hexdigest() for b in (lf, lf.replace(b'\n', b'\r\n'))},
                    'Runtime source changed: ' + name)
            endings.append(name)
    return records, groups, rows, meta, endings


def join_samples(records, rows):
    by_id = {row['sample_id']: row for row in rows}
    ids = {r['sample']['sample_id'] for r in records}
    require(len(by_id) == len(rows) == len(records) == len(ids) == 240 and ids == set(by_id),
            'Missing, foreign or duplicate sample IDs')
    evidence = core.controlled.read_jsonl(FROZEN / 'analyses.jsonl')
    analyses = {a['sample_id']: a for a in evidence}
    require(len(evidence) == len(analyses) and set(analyses) == ids, 'Morphology coverage differs')
    samples = {}
    for rec in records:
        s, d = rec['sample'], rec['design']
        sid = s['sample_id']
        row = by_id[sid]
        value = row['model_result']
        analysis = analyses[sid]
        require(row['status'] == 'ok' and value['sample_id'] == sid and value['status'] == 'ok'
                and row['controlled_record_sha256'] == core.experiment.record_sha256(rec)
                and analysis['sample_sha256'] == core.experiment.record_sha256(s), 'Record binding: ' + sid)
        selected = analysis['analyses'][s['selected_analysis_index']]
        samples[sid] = dict(sample_id=sid, lemma_family_id=d['lemma_family_id'], lemma=s['lemma'], pos=s['pos'],
                            affix_count=s['affix_count'], comparison_group_id=d['comparison_group_id'],
                            context_template_id=d['context_template_id'], form_id=d['form_id'],
                            prefix=s['prefix'], target=s['target'], word_char_length=d['word_char_length'],
                            stem=selected['stem'], stem_char_length=len(selected['stem']),
                            internal_token_boundaries=[end - len(s['prefix']) for _, end in
                                                       value['alignment']['target_token_char_spans'][:-1]],
                            morpheme_ids=d['morpheme_ids'], token_count=value['token_count'],
                            **core.metric_values(value), token_logprobs=value['token_logprobs'],
                            token_predictive_entropies=value['uncertainty']['token_predictive_entropies'],
                            token_target_ranks=value['uncertainty']['token_target_ranks'],
                            lower_in_contrasts=[], higher_in_contrasts=[],
                            controlled_record_sha256=row['controlled_record_sha256'])
    return samples


def difference(low, high):
    return None if low is None or high is None else high - low


def contrasts(records, groups, samples):
    design = core.design_pairs(records, groups)
    require(len(design) == len({p['contrast_id'] for p in design}) == 180 and
            Counter(p['contrast_type'] for p in design) == {k: 30 for k in report.LABELS},
            'Expected six distinct sets of 30 contrasts')
    for p in design:
        a, b = (samples[p[role + '_sample_id']] for role in ('lower', 'higher'))
        require(all(a[k] == b[k] == p[k] for k in GROUP if k != 'lemma')
                and a['lemma'] == b['lemma'] and b['affix_count'] == a['affix_count'] + 1,
                'Wrong endpoints: ' + p['contrast_id'])
        a['lower_in_contrasts'].append(p['contrast_id'])
        b['higher_in_contrasts'].append(p['contrast_id'])
        p['lemma'] = a['lemma']
        p['stem_char_length_difference'] = b['stem_char_length'] - a['stem_char_length']
        for metric in METRICS:
            p['lower_' + metric], p['higher_' + metric] = a[metric], b[metric]
            p['delta_' + metric] = difference(a[metric], b[metric])
    return design


def family_means(pairs):
    keys = (*FAMILY, 'contrast_type', 'affix_transition', 'token_transition')
    result = []
    for key, group in sorted(bucket(pairs, keys).items()):
        require(len(group) == 2 and len({p['context_template_id'] for p in group}) == 2,
                'Incomplete family contrast: ' + str(key))
        row = dict(zip(keys, key))
        row['contrast_ids'] = [p['contrast_id'] for p in group]
        for metric in METRICS:
            field = 'delta_' + metric
            values = [p[field] for p in group]
            row[field] = None if None in values else mean(values)
        result.append(row)
    require(len(result) == 90, 'Expected 90 family-by-contrast units')
    return result


def describe(values):
    v = [x for x in values if x is not None]
    return dict(n=len(v), undefined=len(values) - len(v), mean=mean(v) if v else None,
                median=median(v) if v else None, sd=stdev(v) if len(v) > 1 else None,
                minimum=min(v, default=None), q1=core.shared.percentile(v, .25) if v else None,
                q3=core.shared.percentile(v, .75) if v else None, maximum=max(v, default=None))


def summaries(rows, keys, prefix=''):
    for key, items in sorted(bucket(rows, keys).items()):
        for metric in METRICS:
            values = [r[prefix + metric] for r in items]
            data = dict(zip(keys, key), metric=metric, **describe(values))
            if prefix:
                data.update(positive=sum(x is not None and x > 0 for x in values),
                            negative=sum(x is not None and x < 0 for x in values), zero=values.count(0))
            yield data


def sample_stats(samples):
    fields = ('pos', 'affix_count', 'token_count')
    for keys in ((), ('pos',), ('affix_count',), ('token_count',), fields[:2], fields[1:], fields[::2], fields):
        for row in summaries(samples, keys):
            yield {**dict.fromkeys(fields, 'all'), **row}


def unit_stats(samples, keys):
    for key, rows in sorted(bucket(samples, keys).items()):
        data = dict(zip(keys, key), sample_count=len(rows),
                    two_token_count=sum(r['token_count'] == 2 for r in rows))
        for metric in METRICS:
            for stat, value in describe([r[metric] for r in rows]).items():
                data[f'{metric}_{stat}'] = value
        yield data


def contrast_stats(pairs, units):
    for level, data in [('family', units), ('context', pairs)]:
        for keys in (TYPES, (*TYPES, 'token_transition')):
            for row in summaries(data, keys, 'delta_'):
                yield {'unit': level, 'token_transition': 'all', **row}


def write_table(path, rows):
    def encode(v):
        return json.dumps(v, ensure_ascii=False, allow_nan=False) if isinstance(v, list) else v
    core.shared.write_csv(path, [{k: encode(v) for k, v in r.items()} for r in rows])


def analyze(output):
    output = core.experiment.workspace_path(output)
    if not any(output.is_relative_to(ROOT / parent) for parent in ('results/analysis', '.cache')):
        raise ValueError('Choose a new directory under results/analysis or .cache')
    if output.exists():
        raise FileExistsError(output)
    before = source_hashes()
    records, groups, rows, meta, endings = load_verified()
    joined = join_samples(records, rows)
    pairs = contrasts(records, groups, joined)
    units = family_means(pairs)
    samples = list(joined.values())
    stats = list(sample_stats(samples))
    diffs = list(contrast_stats(pairs, units))
    diag = core.shared.entropy_diagnostic(core.shared.metric_rows(pairs, rows))
    diag['counts_by_token_transition'] = {
        k: dict(contrasts=len(v), nonzero=sum(p['delta_first_token_predictive_entropy'] != 0 for p in v))
        for (k,), v in sorted(bucket(pairs, ('token_transition',)).items())}
    tables = dict(samples=samples, paired_differences=pairs, family_differences=units,
                  sample_summary=stats, contrast_summary=diffs,
                  family_summary=list(unit_stats(samples, FAMILY)), group_summary=list(unit_stats(samples, GROUP)))
    output.mkdir(parents=True, exist_ok=False)
    for name, data in tables.items():
        write_table(output / (name + '.csv'), data)
    report.render(output, samples, pairs, units, stats, diffs, diag)
    require(before == source_hashes(), 'Source changed while computing the report')
    sources = [Path(mod.__file__).resolve() for mod in (core, core.shared, core.controlled, engine,
                                                       core.experiment, report)] + [Path(__file__).resolve()]
    audit = dict(analysis='core_run_001_descriptive', protocol=meta['config']['protocol'],
                 hash_conventions={'protocol.document_sha256': 'UTF-8 LF',
                                   'manifest_sha256': 'canonical JSON of the input filename-to-hash map',
                                   'source_sha256': 'exact file bytes on this checkout'},
                 release_id=meta['readiness']['release_id'], manifest_sha256=meta['readiness']['manifest_sha256'],
                 evaluation_config_id=meta['result_config']['evaluation_config_id'],
                 source_sha256=before, analysis_code_sha256={p.relative_to(ROOT).as_posix(): engine.sha256(p)
                                                           for p in sources},
                 archive_runtime_source_line_ending_only_differences=endings,
                 python=platform.python_version(), packages={k: version(k) for k in ('matplotlib','numpy','markdown-it-py')},
                 coverage=meta['coverage'], reference_controls_passed=meta['reference_controls_passed'],
                 verified_record_sha256=len(joined), verified_directed_contrasts=len(pairs),
                 csv_jsonl_equal=True, source_bytes_unchanged=True, shared_prefix_entropy=diag,
                 bootstrap_performed=False, inference_performed=False, supplementary_data_used=False,
                 table_rows={k: len(v) for k, v in tables.items()},
                 output_sha256={p.name: engine.sha256(p) for p in sorted(output.iterdir())})
    (output / 'validation.json').write_text(core.controlled.json_text(audit), encoding='utf-8', newline='\n')
    return audit


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=OUTPUT)
    print(analyze(parser.parse_args().output_dir)['table_rows'])
