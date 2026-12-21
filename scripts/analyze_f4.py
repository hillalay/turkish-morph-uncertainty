"""Offline F4 analysis of the two complete, pinned v0.7 archives.

Run from the repository root with python -B -m scripts.analyze_f4.
The output must be a new directory under results/analysis or .cache.
"""
import argparse
import csv
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
from statistics import mean
from uuid import uuid4

from scripts import analyze_supplementary_pairs as extra, describe_core_run as f2
from scripts.describe_core_run import ROOT, require, write_table
from scripts import report_f4

core, engine, shared = f2.core, f2.engine, f2.core.shared
OUTPUT = ROOT / 'results/analysis/protocol_v0.7_f4'
SUP = ROOT / 'experiments/experiment_004_length_matched_supplement/run_001'
F3 = ROOT / 'docs/validation/supplement_run_001_f3.json'
DIAG = f2.OUTPUT.parent / 'run_001_first_entropy_diagnostic'
SEED, REPS = 20261213, 5000
KEY = {'core': 'lemma_family_id', 'supplement': 'matched_pair_id'}


def read(file):
    return json.loads(file.read_bytes())


def save(file, data):
    with file.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def hashes(paths):
    return {p.relative_to(ROOT).as_posix(): engine.sha256(p) for p in sorted(paths) if p.is_file()}


def sources():
    return hashes([*engine.RELEASES.rglob('*'), *f2.RUN.iterdir(), *SUP.iterdir(), F3,
                   *f2.OUTPUT.iterdir(), *DIAG.iterdir(), ROOT / 'docs/protocol_review.md',
                   ROOT / 'docs/research_protocol_v0.7.md', *ROOT.glob('configs/*_experiment.v0.7.json'),
                   *(ROOT / name for name in read(f2.RUN / 'metadata.json')['source_sha256'])])


def verify():
    records, groups, rows, meta, _ = f2.load_verified()
    other, manifest, results, sm, coverage = shared.verified_run(SUP, extra.input_hashes, extra.load_inputs)
    archived = read(F3)
    require(coverage['successful_count'] == 140 and sm['status'] == 'ok', 'Incomplete supplement')
    require(engine.sha256(SUP / 'metadata.json') ==
            '73c7cb6c8b1e938fcf109268eaa7acf1a61b21cf259e87f5552098edb4bf7620', 'Unexpected F3 run')
    require({p.name: engine.sha256(p) for p in SUP.iterdir()} == archived['verified_output_sha256'],
            'F3 file set or hash mismatch')
    require(sm['config']['compute'] == meta['config']['compute'] and
            sm['config']['protocol'] == meta['config']['protocol'], 'Experiment configuration mismatch')
    for key in ('result_config', 'model_load', 'runtime_architecture', 'gpu', 'environment',
                'compute_settings', 'tokenizer_backend_sha256', 'eval_mode', 'source_sha256',
                'reference_tolerance', 'reference_comparisons', 'reference_sdpa_operators'):
        require(sm[key] == meta[key], 'Different execution identity: ' + key)
    require(meta['config']['protocol']['document_sha256'] in
            (ROOT / 'docs/protocol_review.md').read_text(encoding='utf-8'), 'Protocol acceptance')
    for cohort, data, m in [('core', records, meta), ('supplement', other, sm)]:
        release = engine.verify_inputs(cohort)
        engine.verify_unchanged((m['config'], data, m['readiness']))
        require(m['readiness']['release_id'] == release['release_id'] and
                m['readiness']['manifest_file_sha256'] == engine.RELEASE_HASHES[cohort] and
                m['readiness']['input_sha256'] == release['input_sha256'] and
                m['config'] == read(ROOT / f'configs/{cohort}_experiment.v0.7.json') and
                m['tokenizer_checks'] == {cohort: len(data)} and
                m['readiness']['approved'] == len(data), cohort + ' release identity')
    require(len({r['sample']['lemma'] for r in other}) == 70, 'Reused supplementary lemma')
    return {'core': (records, core.design_pairs(records, groups), rows, meta),
            'supplement': (other, extra.design_pairs(other, manifest), results, sm)}


def reproduce():
    scratch = ROOT / '.cache' / ('f4_f2_' + uuid4().hex)
    fresh = f2.analyze(scratch)['output_sha256']
    archived = read(f2.OUTPUT / 'validation.json')['output_sha256']
    require(all(engine.sha256(f2.OUTPUT / k) == v for k, v in archived.items()), 'F2 hash mismatch')
    matches = {k: fresh.get(k) == v for k, v in archived.items()}
    require(all(matches[k] for k in matches if k.endswith('.csv')), 'F2 table mismatch')
    return matches


def samples(cohort, records, rows, meta):
    evidence = shared.controlled.read_jsonl(ROOT / meta['config']['dataset_dir'] / 'analyses.jsonl')
    analyses = {r['sample_id']: r for r in evidence}
    measured = {r['sample_id']: r for r in rows}
    require(len(analyses) == len(evidence) == len(measured) == len(records), 'ID coverage')
    output = {}
    for rec in records:
        s, t, d = rec['sample'], rec['tokenization'], rec['design']
        sid = s['sample_id']
        raw, ev = measured[sid], analyses[sid]
        value = raw['model_result']
        require(raw['status'] == 'ok' and value['sample_id'] == sid and
                raw['controlled_record_sha256'] == core.experiment.record_sha256(rec) and
                ev['sample_sha256'] == core.experiment.record_sha256(s) and
                value['alignment'] == t['alignment'] and value['token_count'] == t['token_count'] and
                all(value[k] == v for k, v in meta['result_config'].items()), sid)
        chosen = ev['analyses'][s['selected_analysis_index']]
        stem = chosen['stem']
        require(d['morpheme_ids'] == [m['id'] for m in chosen['morphemes']] and
                len(stem) == d.get('stem_char_length', len(stem)), 'Morphology: ' + sid)
        output[sid] = dict(cohort=cohort, unit_id=d[KEY[cohort]], lemma_family_id=d['lemma_family_id'],
                           context=d['context_template_id'], pos=s['pos'], prefix=s['prefix'],
                           **shared.describe_target(rec), stem=stem, stem_length=len(stem),
                           morphemes=d['morpheme_ids'], target_ids=t['target_token_ids'],
                           **shared.metric_values(value), approved=True, attempted=True, valid=True)
    return output


def units_for(cohort, design, sample):
    """Independent wide-format reconstruction, also used to check the estimators."""
    contexts = []
    for p in design:
        a, b = (sample[p[r + '_sample_id']] for r in ('lower', 'higher'))
        require(p[KEY[cohort]] == a['unit_id'] == b['unit_id'] and p['affix_count_difference'] == 1,
                'Pair binding: ' + p['contrast_id'])
        stem_delta = b['stem_length'] - a['stem_length']
        if cohort == 'supplement':
            require(p['joint_match'] and p['token_transition'] == '2->2' and stem_delta == -2,
                    'Unexpected supplementary match')
        values = {'delta_' + k: f2.difference(a[k], b[k]) for k in shared.METRICS}
        contexts.append(dict(cohort=cohort, unit_id=a['unit_id'], **p, stem_delta=stem_delta,
                             shared_first_id=a['target_ids'][0] == b['target_ids'][0], **values))
    units = []
    fields = ('cohort', 'pos', 'contrast_type', 'affix_transition', 'unit_id')
    for key, both in sorted(f2.bucket(contexts, fields).items()):
        require(len(both) == len({p['context_template_id'] for p in both}) == 2 and
                len({p['token_transition'] for p in both}) == 1, 'Incomplete two-context unit')
        row = dict(zip(fields, key))
        a, b = both
        row.update(contrast_ids=[a['contrast_id'], b['contrast_id']],
                   lower_lemma=a['lower_lemma'], higher_lemma=a['higher_lemma'],
                   token_transition=a['token_transition'], stem_deltas=[a['stem_delta'], b['stem_delta']],
                   boundary_match_both=all(p['internal_token_boundary_match'] is True for p in both))
        for metric in shared.METRICS:
            field = 'delta_' + metric
            row[field] = None if None in (a[field], b[field]) else mean([a[field], b[field]])
        units.append(row)
    require(len(units) == (90 if cohort == 'core' else 35), 'Unit coverage')
    if cohort == 'supplement':
        require({r['unit_id'] for r in units if r['boundary_match_both']} ==
                set('V03 V04 V08 V12 V14 V15 V17'.split()), 'Internal boundary flags')
    return contexts, units

def flatten(cohort, summary, units):
    """Retain empty strata, missing IDs and empirical unit distributions."""
    key = 'family' if cohort == 'core' else 'pair'
    stratum = summary.get('stratum', 'all')
    contrast, metric = summary['contrast_type'], summary['metric']
    rows = [u for u in units if u['contrast_type'] == contrast]
    affixes = rows[0]['affix_transition']
    if stratum != 'all':
        allowed = {'same_token_count': ('1->1', '2->2'), 'single_single': ('1->1',),
                   'multi_multi': ('2->2',), 'mixed_token_count': ('1->2',)}
        rows = [u for u in rows if u['token_transition'] in allowed[stratum]]
    values = {u['unit_id']: u['delta_' + metric] for u in rows}
    eligible = {k: v for k, v in values.items() if v is not None}
    require(eligible == summary[key + '_means'] and len(values) == summary['planned_' + key + '_count'],
            'Bootstrap unit mismatch')
    stats = f2.describe(list(values.values()))
    ci = summary.get('percentile_95_interval', summary.get('percentile_interval'))
    require(stats['mean'] == summary['mean_difference'] and bool(ci) == (len(eligible) >= 2),
            'Unexpected estimate or CI')
    return dict(cohort=cohort, pos=summary['pos'], contrast_type=contrast, affix_transition=affixes,
                metric=metric, stratum=stratum, planned_units=len(values), contexts=2*len(eligible),
                **stats, positive=sum(v > 0 for v in eligible.values()),
                negative=sum(v < 0 for v in eligible.values()), zero=list(eligible.values()).count(0),
                excluded=sorted(set(values)-set(eligible)), ci_low=ci[0] if ci else None,
                ci_high=ci[1] if ci else None, resampling_unit=KEY[cohort], replicates=REPS if ci else 0)


def check_entropy(cohort, pairs):
    diagnostic = shared.entropy_diagnostic(pairs)
    if cohort == 'core':
        audit = read(DIAG / 'audit.json')
        require(engine.sha256(DIAG / 'comparisons.csv') == audit['sha256_lf']['comparisons.csv'],
                'F2.1 comparison file changed')
        with (DIAG / 'comparisons.csv').open(encoding='utf-8', newline='') as stream:
            prior = list(csv.DictReader(stream))
        current = {r['contrast_id']: r['difference'] for r in pairs
                   if r['metric'] == 'first_token_predictive_entropy'}
        require(len(prior) == 180 and current == {p['contrast_id']: float(p['stored_delta']) for p in prior},
                'F2.1 delta mismatch')
        diagnostic['nonzero_with_equal_logits'] = sum(float(p['stored_delta']) != 0 and
                                                     p['logits_unequal'] == '0' for p in prior)
        require(diagnostic['nonzero_with_equal_logits'] == 63 and
                len(diagnostic['nonzero_differences']) == 68, 'F2.1 discrepancy count')
    else:
        prior = read(F3)['numerical_diagnostics']
        current = {r['contrast_id']: r['difference'] for r in pairs
                   if r['metric'] == 'first_token_predictive_entropy'}
        require(current == prior['first_entropy_deltas'] and diagnostic ==
                dict(prior['shared_prefix_entropy'], expected_first_token_difference=0), 'F3 H1 mismatch')
    return diagnostic


def analyze_cohort(cohort, bundle, dest):
    records, design, rows, meta = bundle
    sample = samples(cohort, records, rows, meta)
    contexts, units = units_for(cohort, design, sample)
    pairs = shared.metric_rows(design, rows)
    diagnostic = check_entropy(cohort, pairs)
    module = core if cohort == 'core' else extra
    estimates = module.summarize_pairs(pairs, repetitions=REPS, seed=SEED)
    table = [flatten(cohort, r, units) for r in estimates['summaries']]
    # The legacy method labels predate acceptance. Preserve the numeric output unchanged.
    method = dict(estimates['method'], protocol_status=meta['config']['protocol']['status'],
                  analysis_role='v0.7 planned', confidence=.95)
    path = dest / cohort
    path.mkdir()
    write_table(path / 'samples.csv', list(sample.values()))
    write_table(path / 'sample_summary.csv', list(f2.sample_stats(list(sample.values()))))
    write_table(path / 'contexts.csv', contexts)
    write_table(path / 'units.csv', units)
    write_table(path / 'estimates.csv', table)
    save(path / 'bootstrap.json', dict(method=method, summaries=estimates['summaries']))
    coverage = dict(release_id=meta['readiness']['release_id'], input_sha256=meta['readiness']['input_sha256'],
                    manifest_sha256=meta['readiness']['manifest_sha256'], output_sha256=meta['output_sha256'],
                    references=meta['reference_comparisons'], measurement=meta['coverage'],
                    design=shared.design_summary(records, design, KEY[cohort]),
                    shared_prefix_entropy=diagnostic, intervals=sum(bool(r['replicates']) for r in table))
    return dict(sample=list(sample.values()), contexts=contexts, units=units, estimates=table, coverage=coverage)


def analyze(output):
    output = core.experiment.workspace_path(output)
    require(any(output.is_relative_to(ROOT / loc) for loc in ('.cache', 'results/analysis')),
            'Choose a new results/analysis or .cache directory')
    if output.exists():
        raise FileExistsError(output)
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / '.cache/mpl_f4'))
    before = sources()
    bundles = verify()
    matched = reproduce()
    output.mkdir(parents=True)
    data = {k: analyze_cohort(k, v, output) for k, v in bundles.items()}
    estimates = [r for k in data for r in data[k]['estimates']]
    require(len(estimates) == 192, 'Expected 180 core and 12 supplementary rows')
    write_table(output / 'comparisons.csv', [r for r in estimates if r['stratum'] == 'all'])
    report_f4.render(output, data, matched)
    require(sources() == before, 'Input files changed')
    meta = bundles['core'][3]
    validation = dict(inputs_sha256=before, input_bytes_unchanged=True, f2_reproduction=matched,
                      identity=meta['result_config'], protocol=meta['config']['protocol'],
                      verified_same_runtime=True, seed=SEED, repetitions=REPS, pooled_estimates=False,
                      cohorts={k: v['coverage'] for k, v in data.items()},
                      python=platform.python_version(),
                      packages={k: version(k) for k in ('matplotlib', 'numpy', 'markdown-it-py', 'jsonschema')},
                      analysis_sha256=hashes([Path(m.__file__).resolve() for m in
                          (core, extra, shared, f2, f2.report, report_f4, engine)] +
                          [Path(__file__).resolve(), report_f4.TEMPLATE]),
                      outputs_sha256={p.relative_to(output).as_posix(): engine.sha256(p)
                                      for p in sorted(output.rglob('*')) if p.is_file()})
    save(output / 'verification.json', validation)
    return validation


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=OUTPUT)
    audit = analyze(parser.parse_args().output_dir)
    print('Bootstrap intervals:', {k: v['intervals'] for k, v in audit['cohorts'].items()})
