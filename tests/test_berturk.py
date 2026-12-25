"""Checks for PLL-word-l2r and independent reconstruction of extension estimates."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
import random
from statistics import fmean
import unittest

from scripts import analyze_berturk as analysis, run_berturk as bert
from scripts.analyze_f4 import ROOT, read

OUT = analysis.OUT


def jsonl(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def interval(values, row):
    seed = 20261213
    if row['cohort'] == 'core':
        stratum = 'all' if row['scope'] == 'full' else 'same_token_count'
        key = json.dumps([seed, row['pos'], row['contrast'], row['nafie_metric'], stratum])
        seed = int(sha256(key.encode()).hexdigest()[:16], 16)
    rng = random.Random(seed)
    draws = sorted(fmean(rng.choices(values, k=len(values))) for _ in range(5000))
    return (draws[124]*.025 + draws[125]*.975, draws[4874]*.975 + draws[4875]*.025)


class BerturkTests(unittest.TestCase):
    def test_mask_only_remaining_pieces(self):
        self.assertEqual(list(bert.masks([8, 9], [10, 15, 17])),
                         [([2, 8, 9, 4, 4, 4, 3], 3, 10), ([2, 8, 9, 10, 4, 4, 3], 4, 15),
                          ([2, 8, 9, 10, 15, 4, 3], 5, 17)])
        self.assertEqual(list(bert.masks([7], [10])), [([2, 7, 4, 3], 2, 10)])

    def test_selected_logits_and_tied_rank(self):
        try:
            import torch
        except ImportError:
            self.skipTest('Torch unavailable')
        from types import SimpleNamespace
        class Dummy:
            device = 'cpu'

            def __call__(self, input_ids, attention_mask):
                ids = input_ids[0].tolist()
                pos = ids.index(4)
                logits = torch.zeros(1, len(ids), 32000)
                logits[0, pos, 9] = math.log(3)
                return SimpleNamespace(logits=logits)
        score = bert.measure(Dummy(), dict(sample_id='test', prefix_ids=[25], target_ids=[9, 12],
                             token_count=2, pieces=['a', '##b'], spans=[[1, 2], [2, 3]]))
        self.assertAlmostEqual(score['neg_pll_word_l2r'], 2*math.log(32002)-math.log(3), places=4)
        self.assertEqual(score['ranks'], [1, 2])
        # CPU FP32 log_softmax can lose ~1e-5 in the normalizer on 32k nearly
        # equal logits. Separate that error from the entropy reduction itself.
        lp0, lp9 = score['logprobs'][1], score['logprobs'][0]
        expected = -(31999*math.exp(lp0)*lp0 + math.exp(lp9)*lp9)
        self.assertAlmostEqual(score['mean_entropy'], expected, delta=5e-6)
        self.assertAlmostEqual(score['mean_entropy'], math.log(32002)-3/32002*math.log(3), delta=1.2e-4)
        with self.assertRaises(ValueError):
            bert.validate(dict(score, logprobs=[float('nan'), 0]))

    def test_inputs_and_coverage(self):
        meta = read(OUT/'metadata.json')
        self.assertEqual(meta['f4_estimates_and_intervals_reproduced'], 24)
        for base, entries in [(ROOT, meta['inputs']), (OUT, meta['output_sha256'])]:
            for k, h in entries.items():
                self.assertEqual(sha256((base/k).read_bytes()).hexdigest(), h, k)
        for c, n in [('core', 240), ('supplement', 140)]:
            records, _, _, original = analysis.f4.verify()[c]
            rows, run = analysis.load(c, records, original, ROOT/'experiments')
            self.assertEqual(len(rows), n)
            self.assertEqual(set(run['exact_repeats_by_k']), set(run['token_counts']))
            for item in rows.values():
                self.assertTrue(all(i >= 5 for i in item['target_ids'] + item['prefix_ids']))
                self.assertEqual(item['spans'][0][0] + sum(len(p.removeprefix('##')) for p in item['pieces']),
                                 item['spans'][-1][-1])

    def test_full_matching(self):
        rows = analysis.table(OUT/'supplement_units.csv')
        self.assertEqual(len(rows), 35)
        self.assertEqual(len({x for r in rows for x in json.loads(r['context_ids'])}), 70)
        self.assertEqual(Counter(r['pos'] for r in rows if r['common_equal_k']=='True'), {'NOUN':17,'VERB':15})
        self.assertEqual({r['unit_id'] for r in rows if r['common_equal_k']=='False'}, {'V06', 'V12', 'N03'})

    def test_independent_estimates(self):
        effects = read(OUT/'effects.json')
        self.assertEqual(len(effects), 36)
        for cohort, name in bert.RUNS.items():
            bert_rows = {r['sample_id']: r for r in jsonl(ROOT/'experiments'/name/'run_001/results.jsonl')}
            naf_dir = analysis.f4.SUP if cohort == 'supplement' else analysis.f4.f2.RUN
            naf_rows = {r['sample_id']: r['model_result'] for r in jsonl(naf_dir/'results.jsonl')}
            path = ROOT/'data/releases/protocol_v0.7'/cohort/'inputs'
            if cohort == 'core':
                design = [(c['contrast_type'], g['lemma_family_id'], c['lower_affix_sample_id'],
                           c['higher_affix_sample_id']) for g in read(path/'groups.json') for c in g['contrasts']]
            else:
                design = [(c['contrast_type'], c['matched_pair_id'], c['lower_sample_id'], c['higher_sample_id'])
                          for c in read(path/'matched_pairs.json')]
            for r in effects:
                if r['cohort'] != cohort:
                    continue
                pairs = defaultdict(list)
                for contrast, uid, lo, hi in design:
                    if contrast != r['contrast']:
                        continue
                    if r['scope'] == 'common_equal_k' and any(
                            d[lo]['token_count'] != d[hi]['token_count'] for d in [bert_rows, naf_rows]):
                        continue
                    pairs[uid].append((lo, hi))
                self.assertEqual(len(pairs), r['units'])
                self.assertTrue(all(len(v) == 2 for v in pairs.values()))
                changes = []
                for model, data in [('nafie', naf_rows), ('berturk', bert_rows)]:
                    def value(sid):
                        x = data[sid]
                        if r['endpoint'] == 'entropy':
                            return fmean(x['entropies'] if model == 'berturk' else
                                         x['uncertainty']['token_predictive_entropies'])
                        lp = x['logprobs'] if model == 'berturk' else x['token_logprobs']
                        return -sum(lp) if r['endpoint'] == 'cost' else -fmean(lp)
                    values = [fmean(value(b)-value(a) for a, b in pairs[k]) for k in sorted(pairs)]
                    changes.append(values)
                    for suffix, v in zip(('delta','low','high'), (fmean(values), *interval(values, r))):
                        self.assertAlmostEqual(r[model+'_'+suffix], v, places=10)
                products = [a*b for a,b in zip(*changes)]
                self.assertEqual((r['agree'], r['disagree'], r['zero']),
                                 (sum(v>0 for v in products), sum(v<0 for v in products), products.count(0)))
