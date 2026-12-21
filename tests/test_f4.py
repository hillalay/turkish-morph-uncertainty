"""Independent checks for the committed-format F4 tables. No model or analysis imports."""
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/analysis/protocol_v0.7_f4'
FROZEN = ROOT / 'data/releases/protocol_v0.7'


def read(path):
    return json.loads(path.read_bytes())


def table(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def metric(x, name):
    u = x['uncertainty']
    ent = u['token_predictive_entropies']
    ranks = u['token_target_ranks']
    nll = -sum(x['token_logprobs'])
    return {'word_nll': nll, 'token_normalized_nll': nll / x['token_count'],
            'first_token_predictive_entropy': ent[0],
            'mean_token_predictive_entropy': sum(ent)/len(ent),
            'mean_subsequent_token_entropy': ent[1] if len(ent) == 2 else None,
            'mean_token_target_rank': sum(ranks)/len(ranks)}[name]


def reconstruct(cohort):
    if cohort == 'core':
        run = 'experiment_003_controlled_morphology'
        groups = read(FROZEN / cohort / 'inputs/groups.json')
        links = [(g['lemma_family_id'], c['contrast_type'], c['lower_affix_sample_id'],
                  c['higher_affix_sample_id']) for g in groups for c in g['contrasts']]
    else:
        run = 'experiment_004_length_matched_supplement'
        pairs = read(FROZEN / cohort / 'inputs/matched_pairs.json')
        links = [(p['matched_pair_id'], p['contrast_type'], p['lower_sample_id'],
                  p['higher_sample_id']) for p in pairs]
    rows = (ROOT / 'experiments' / run / 'run_001/results.jsonl').read_bytes().splitlines()
    lookup = {r['sample_id']: r['model_result'] for r in map(json.loads, rows)}
    cells = defaultdict(lambda: defaultdict(list))
    for uid, contrast, low, high in links:
        x, y = lookup[low], lookup[high]
        strata = ['all']
        if cohort == 'core':
            if x['token_count'] != y['token_count']:
                strata.append('mixed_token_count')
            else:
                strata.extend(['same_token_count', 'single_single' if x['token_count'] == 1 else 'multi_multi'])
        for st in strata:
            cells[contrast, st][uid].append((x, y))
    return cells


def independent_ci(values, seed):
    # Uniform indexing, compensated sums and direct interpolation at the two
    # fractional order statistics for 5,000 draws (indices 124.975 and 4874.025).
    rng = random.Random(seed)
    n = len(values)
    draws = sorted(math.fsum(values[int(rng.random()*n)] for _ in range(n))/n
                   for _ in range(5000))
    return (.025*draws[124] + .975*draws[125], .975*draws[4874] + .025*draws[4875])


class F4Test(unittest.TestCase):
    def test_reconstruct_all_estimates(self):
        for cohort, size, count in [('core', 180, 124), ('supplement', 12, 12)]:
            cells = reconstruct(cohort)
            rows = table(OUT / cohort / 'estimates.csv')
            self.assertEqual(len(rows), size)
            intervals = 0
            for r in rows:
                self.assertEqual(r['cohort'], cohort)
                name, kind, layer = r['metric'], r['contrast_type'], r['stratum']
                groups = cells[kind, layer]
                self.assertEqual(len(groups), int(r['planned_units']))
                values = []
                for uid in sorted(groups):
                    pair = groups[uid]
                    self.assertEqual(len(pair), 2)
                    parts = [(metric(x, name), metric(y, name)) for x, y in pair]
                    if all(a is not None and b is not None for a, b in parts):
                        values.append(sum(b-a for a, b in parts)/2)
                n = len(values)
                self.assertEqual(int(r['n']), n)
                self.assertEqual(int(r['undefined']), len(groups)-n)
                self.assertEqual(int(r['contexts']), 2*n)
                if n:
                    self.assertTrue(math.isclose(float(r['mean']), math.fsum(values)/n,
                                                 rel_tol=1e-13, abs_tol=1e-15))
                else:
                    self.assertEqual(r['mean'], '')
                if n < 2:
                    self.assertEqual((r['ci_low'], r['ci_high'], r['replicates']), ('', '', '0'))
                    continue
                seed = 20261213
                if cohort == 'core':
                    material = json.dumps([seed, r['pos'], kind, name, layer]).encode()
                    seed = int(hashlib.sha256(material).hexdigest()[:16], 16)
                self.assertEqual(r['replicates'], '5000')
                for expected, k in zip(independent_ci(values, seed), ['ci_low', 'ci_high']):
                    self.assertTrue(math.isclose(expected, float(r[k]), rel_tol=1e-12, abs_tol=1e-12),
                                    (cohort, name, kind, layer, expected, r[k]))
                intervals += 1
            self.assertEqual(intervals, count)

    def test_report_and_integrity(self):
        audit = read(OUT / 'verification.json')
        self.assertEqual(len(audit['f2_reproduction']), 12)
        self.assertTrue(all(audit['f2_reproduction'].values()))
        self.assertTrue(audit['input_bytes_unchanged'])
        for name, digest in audit['outputs_sha256'].items():
            self.assertEqual(hashlib.sha256((OUT / name).read_bytes()).hexdigest(), digest)
        text = (OUT / 'report.md').read_text(encoding='utf-8')
        for name in re.findall(r'\]\(([^)]+)\)', text):
            self.assertTrue((OUT / name).is_file(), name)
        self.assertEqual((OUT / 'report.html').read_text(encoding='utf-8').count('data:image/png'), 2)
        for cohort, n, nz in [('core', 180, 68), ('supplement', 70, 0)]:
            rows = table(OUT / cohort / 'contexts.csv')
            self.assertEqual(len({r['contrast_id'] for r in rows}), n)
            self.assertEqual(sum(float(r['delta_first_token_predictive_entropy']) != 0 for r in rows), nz)
        for row in table(OUT / 'supplement/units.csv'):
            self.assertEqual(float(row['delta_word_nll']), 2*float(row['delta_token_normalized_nll']))
            self.assertEqual(float(row['delta_mean_subsequent_token_entropy']),
                             2*float(row['delta_mean_token_predictive_entropy']))
