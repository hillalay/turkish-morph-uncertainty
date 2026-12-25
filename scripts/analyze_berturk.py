"""Experiment 007. Paired changes only, using the v0.7 estimators."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean
from scripts import analyze_f4 as f4, run_berturk as bert
from scripts.describe_core_run import ROOT, bucket, require, write_table

OUT = ROOT / 'experiments/experiment_007_model_comparison/run_001'
ENDPOINTS = {'cost': ('word_nll', 'neg_pll_word_l2r'), 'per_token': ('token_normalized_nll', 'cost_per_piece'),
             'entropy': ('mean_token_predictive_entropy', 'mean_entropy')}


def table(path):
    with path.open(encoding='utf8', newline='') as stream:
        return list(csv.DictReader(stream))


def load(cohort, records, nafie_meta, root):
    folder = root / bert.RUNS[cohort] / 'run_001'
    meta = f4.read(folder / 'metadata.json')
    runtime = meta['runtime']
    require(meta['protocol'] == bert.protocol() and meta['started_utc'] > meta['protocol']['created_utc']
            and meta['status'] == 'ok' and meta['cohort'] == cohort
            and runtime['revision'] == runtime['tokenizer_revision'] == bert.REV
            and runtime['model_id'] == bert.MODEL and runtime['snapshot_sha256'] == bert.FILES
            and meta['frozen_inputs'] == nafie_meta['readiness']['input_sha256']
            and meta['frozen_manifest'] == nafie_meta['readiness']['manifest_file_sha256']
            and meta['output_sha256'] == {name: f4.engine.sha256(folder / name)
                                          for name in ('results.csv', 'results.jsonl')}
            and all(f4.engine.sha256(ROOT / k) == v for k, v in meta['source_sha256'].items()),
            'Run identity or checksums: ' + cohort)
    rows = [json.loads(line) for line in (folder / 'results.jsonl').read_bytes().splitlines()]
    require(len(rows) == len(records) == meta['count'], 'Coverage')
    for rec, row in zip(records, rows):
        bert.validate(row)
        s = rec['sample']
        require(row['sample_id'] == s['sample_id'] and
                ''.join(t.removeprefix('##') for t in row['pieces']) == s['target']
                and row['spans'][0][0] == len(s['prefix']) and
                row['spans'][-1][1] == len(s['prefix'] + s['target']), 'Sample or span mismatch')
    return {r['sample_id']: r for r in rows}, meta


def pair_data(cohort, design, nafie, masked):
    contexts = []
    for p in design:
        a, b = p['lower_sample_id'], p['higher_sample_id']
        lo, hi = masked[a], masked[b]
        require(lo['prefix_ids'] == hi['prefix_ids'] and p['affix_count_difference'] == 1, 'Pair mismatch')
        if lo['token_count'] == hi['token_count']:
            require(lo['entropies'][0] == hi['entropies'][0], 'First-mask discrepancy')
        row = dict(cohort=cohort, unit_id=p[f4.KEY[cohort]], contrast_type=p['contrast_type'],
                   pos=p['pos'], affixes=p['affix_transition'], context=p['context_template_id'],
                   contrast_id=p['contrast_id'], lower_id=a, higher_id=b, lower=p['lower_target'],
                   higher=p['higher_target'], equal_chars=p['character_length_match'],
                   nafie_k=[p['lower_token_count'], p['higher_token_count']],
                   berturk_k=[lo['token_count'], hi['token_count']],
                   delta_first_mask_entropy=hi['entropies'][0] - lo['entropies'][0])
        for endpoint, (n, m) in ENDPOINTS.items():
            row['nafie_' + endpoint] = nafie[b][n] - nafie[a][n]
            row['berturk_' + endpoint] = hi[m] - lo[m]
        contexts.append(row)
    units = []
    for (ctype, uid), both in sorted(bucket(contexts, ('contrast_type', 'unit_id')).items()):
        r, s = both
        require(r['context'] != s['context'] and all(r[key] == s[key] for key in
                ('lower', 'higher', 'nafie_k', 'berturk_k', 'equal_chars', 'affixes', 'pos')), 'Context mismatch')
        same = all(k[0] == k[1] for k in [r['nafie_k'], r['berturk_k']])
        if cohort == 'supplement':
            require(r['equal_chars'] and r['nafie_k'] == [2, 2], 'Supplement design')
        unit = {k: r[k] for k in ('cohort', 'unit_id', 'contrast_type', 'pos', 'affixes', 'lower',
                                  'higher', 'equal_chars', 'nafie_k', 'berturk_k')}
        unit.update(context_ids=[x['contrast_id'] for x in both], common_equal_k=same)
        for model in ('nafie', 'berturk'):
            for endpoint in ENDPOINTS:
                field = model + '_' + endpoint
                unit[field] = mean(x[field] for x in both)
        units.append(unit)
    require(len(units) == (90 if cohort == 'core' else 35) and
            len({u['unit_id'] for u in units}) == (30 if cohort == 'core' else 35), 'Unit count')
    return contexts, units


def estimates(cohort, scope, data, endpoint, model):
    field = model + '_' + endpoint
    # Keep F4's RNG key for both models. The quantities have separate names in the output.
    metric = ENDPOINTS[endpoint][0]
    keep = {u['unit_id']: u for u in data}
    expected = {i: u[field] for i, u in keep.items()}
    if cohort == 'core':
        rows = [dict(lemma_family_id=r['unit_id'], contrast_type=r['contrast_type'], pos=r['pos'],
                     contrast_id=r['contrast_id'], metric=metric, status='ok', difference=r[field],
                     lower_token_count=r[model + '_k'][0], higher_token_count=r[model + '_k'][1])
                for u in data for r in u['rows']]
        target = 'all' if scope == 'full' else 'same_token_count'
        summaries = f4.core.summarize_pairs(rows, repetitions=f4.REPS, seed=f4.SEED)['summaries']
        result, = [x for x in summaries if x['stratum'] == target]
        require(result['family_means'] == expected, 'Core aggregation')
        ci = result['percentile_95_interval']
    else:
        ci = f4.extra.matched_interval(expected, repetitions=f4.REPS, seed=f4.SEED, confidence=.95)
    return mean(expected.values()), *(ci or [None, None])


def summarize(cohort, contexts, units):
    archived = {(r['contrast_type'], r['metric']): r for r in table(f4.OUTPUT / cohort / 'estimates.csv')
                if r['stratum'] == 'all'}
    by_id = {r['contrast_id']: r for r in contexts}
    results = []
    for (contrast,), group in bucket(units, ('contrast_type',)).items():
        for scope in ('full', 'common_equal_k'):
            selected = [dict(u, rows=[by_id[i] for i in u['context_ids']]) for u in group
                        if scope == 'full' or u['common_equal_k']]
            require(selected, 'Empty subset')
            primary = scope == ('full' if cohort == 'core' else 'common_equal_k')
            for endpoint, (n, m) in ENDPOINTS.items():
                if cohort == 'core' and not primary and endpoint != 'cost':
                    continue
                x = estimates(cohort, scope, selected, endpoint, 'nafie')
                y = estimates(cohort, scope, selected, endpoint, 'berturk')
                if scope == 'full':
                    ref = archived[contrast, n]
                    require(x == tuple(float(ref[k]) for k in ('mean', 'ci_low', 'ci_high'))
                            and len(selected) == int(ref['n']), 'F4 reproduction: ' + contrast + n)
                products = [u['nafie_' + endpoint] * u['berturk_' + endpoint] for u in selected]
                results.append(dict(cohort=cohort, scope=scope, role='main' if primary else 'sensitivity',
                                    pos=group[0]['pos'], contrast=contrast, affixes=group[0]['affixes'],
                                    endpoint=endpoint, units=len(selected), contexts=2*len(selected),
                                    nafie_metric=n, nafie_delta=x[0], nafie_low=x[1], nafie_high=x[2],
                                    berturk_metric=m, berturk_delta=y[0], berturk_low=y[1], berturk_high=y[2],
                                    direction='same' if x[0]*y[0] > 0 else 'opposite' if x[0]*y[0] < 0 else 'zero',
                                    agree=sum(v > 0 for v in products), disagree=sum(v < 0 for v in products),
                                    zero=sum(v == 0 for v in products)))
    return results


def analyze(out, runs):
    require(out == OUT or out.is_relative_to(ROOT / '.cache'), 'Choose a fresh analysis destination')
    require(not out.exists(), 'Existing output')
    archives = f4.verify()
    summaries, details, sources, runtimes = [], {}, [], []
    for cohort, (records, design, original, meta) in archives.items():
        nafie = f4.samples(cohort, records, original, meta)
        masked, info = load(cohort, records, meta, runs)
        runtimes.append(info['runtime'])
        contexts, units = pair_data(cohort, design, nafie, masked)
        summaries.extend(summarize(cohort, contexts, units))
        details[cohort] = contexts, units
        sources.extend([*(runs / bert.RUNS[cohort] / 'run_001').iterdir(),
                        f4.OUTPUT / cohort / 'estimates.csv'])
    require(runtimes[0] == runtimes[1], 'Different BERTurk runtimes')
    out.mkdir(parents=True)
    for cohort, (contexts, units) in details.items():
        write_table(out / (cohort + '_contexts.csv'), contexts)
        write_table(out / (cohort + '_units.csv'), units)
    write_table(out / 'effects.csv', summaries)
    f4.save(out / 'effects.json', summaries)
    f4.save(out / 'metadata.json', dict(experiment='007', protocol=bert.protocol(), computed_utc=bert.now(),
            repetitions=f4.REPS, seed=f4.SEED, interval='95% cluster percentile, linear interpolation',
            clusters=f4.KEY, change='higher minus lower', pooling=False,
            nafie_revision=archives['core'][3]['config']['compute']['model_revision'],
            berturk_revision=bert.REV, f4_estimates_and_intervals_reproduced=sum(
                r['scope'] == 'full' for r in summaries),
            inputs={**f4.sources(), **f4.hashes([*sources, Path(__file__), bert.PLAN, bert.LOCK,
                    ROOT / 'scripts/run_berturk.py', ROOT / 'scripts/analyze_f4.py',
                    ROOT / 'scripts/analyze_controlled_pairs.py', ROOT / 'scripts/paired_analysis.py',
                    ROOT / 'scripts/analyze_supplementary_pairs.py'])},
            output_sha256={p.name: f4.engine.sha256(p) for p in out.iterdir()}))
    print('Verified', len(summaries), 'paired summaries in', out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--runs', type=Path, default=ROOT / 'experiments')
    args = parser.parse_args()
    analyze(args.output.resolve(), args.runs.resolve())
