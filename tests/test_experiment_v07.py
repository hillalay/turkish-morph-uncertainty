"""Read-only fixtures and synthetic logits. No model loading or dataset scoring."""

from collections import Counter
from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from scripts import experiment_v07 as engine, runtime_v07 as runtime
from scripts import run_core_experiment as core, run_supplementary_experiment as extra
from scripts import paired_analysis
from turkish_llm_morphology.token_nll import compute_token_nll

TMP = engine.ROOT / '.cache/verification_tmp'
TMP.mkdir(parents=True, exist_ok=True)


def config(name):
    return json.loads((engine.ROOT / f'configs/{name}_experiment.v0.7.json').read_bytes())


class FrozenRunners(unittest.TestCase):
    def test_same_profile_and_distinct_release_and_output(self):
        a, b = config('core'), config('supplement')
        for key in ('protocol', 'compute'):
            self.assertEqual(a[key], b[key])
        for key in ('experiment_id', 'dataset_dir', 'dataset_release', 'plan_path'):
            self.assertNotEqual(a[key], b[key])
        for name in ('core', 'supplement'):
            release = engine.verify_inputs(name)
            data = config(name)
            engine.check_config(name, data, release)
            for key, value in [('primary_metric', 'token_normalized_nll'), ('version', 'v0.6'),
                               ('reviewers', list(reversed(data['protocol']['reviewers'])))]:
                changed = deepcopy(data)
                changed['protocol'][key] = value
                with self.assertRaises(ValueError):
                    engine.check_config(name, changed, release)
            data['dataset_dir'] = 'data/pilot'
            with self.assertRaises(ValueError):
                engine.check_config(name, data, release)

    def test_core_coverage_and_direction(self):
        records, groups = core.core.load_inputs(engine.RELEASES / 'core/inputs')
        pairs = core.core.design_pairs(records, groups)
        self.assertEqual((len(records), len(groups), len(pairs)), (240, 60, 180))
        self.assertEqual(len({p['lemma_family_id'] for p in pairs}), 30)
        self.assertEqual(sorted(Counter(p['contrast_type'] for p in pairs).values()), [30] * 6)
        self.assertTrue(all(p['affix_count_difference'] == 1 for p in pairs))

    def test_supplement_replays_all_contexts_and_rejects_swaps(self):
        with patch.object(extra.supplement.supplement, 'run') as rebuild:
            cfg, rows, ready = extra.prepare()
            rebuild.assert_called_once_with(engine.ROOT / cfg['dataset_dir'], check=True)
        self.assertEqual((len(rows), ready['approved'], ready['comparison_count']), (140, 140, 70))
        self.assertEqual(len(ready['input_sha256']), 8)
        folder = engine.ROOT / cfg['dataset_dir']
        pairs = json.loads((folder / 'matched_pairs.json').read_bytes())
        self.assertEqual(Counter(p['pos'] for p in pairs), {'NOUN': 36, 'VERB': 34})
        self.assertEqual(len({r['sample']['lemma'] for r in rows}), 70)
        self.assertEqual(len({p['matched_pair_id'] for p in pairs}), 35)
        self.assertEqual({p['comparison_id'] for p in pairs},
                         {p['matched_pair_id'] + suffix for p in pairs for suffix in ('-a', '-b')})
        self.assertEqual({p[role + '_sample_id'] for p in pairs for role in ('lower', 'higher')},
                         {r['sample']['sample_id'] for r in rows})
        with self.assertRaises(ValueError):
            extra.supplement.design_pairs(rows[:-1], pairs)
        pairs[0]['higher_sample_id'] = pairs[1]['higher_sample_id']
        with self.assertRaises(ValueError):
            extra.supplement.design_pairs(rows, pairs)

    def test_no_candidate_loop_without_references(self):
        with tempfile.TemporaryDirectory(dir=TMP) as tmp:
            score = Mock()
            with self.assertRaises(RuntimeError):
                engine.measure(Path(tmp), ({}, [], {}), score, {'reference_controls_passed': False})
            score.assert_not_called()
            self.assertFalse(list(Path(tmp).iterdir()))

    def test_reference_failure_stops_at_first_deviation(self):
        # Replay only archived pilot rows in memory, perturbing the second value.
        pilot = runtime.baseline.SPRINT2_OUTPUT
        rows = engine.legacy.read_jsonl(pilot / 'results.jsonl')[:4]
        outcomes = [r['model_result'] for r in rows]
        outcomes[1]['word_nll'] += 0.01
        outcomes[1]['token_normalized_nll'] += 0.01
        outcomes[1]['token_logprobs'][0] -= 0.01
        score = Mock(side_effect=outcomes)
        meta = {'result_config': json.loads(runtime.PILOT.read_bytes())['result_config']}
        with tempfile.TemporaryDirectory(dir=TMP) as tmp:
            with self.assertRaisesRegex(RuntimeError, 'morph-v1-002'):
                runtime.references(Path(tmp), score, meta)
            self.assertEqual(score.call_count, 2)
            self.assertFalse(meta['reference_controls_passed'])
            self.assertEqual([x['pass'] for x in meta['reference_comparisons']], [True, False])
            self.assertFalse((Path(tmp) / 'results.jsonl').exists())

    @unittest.skipUnless(importlib.util.find_spec('torch'), 'PyTorch required')
    def test_v07_shift_nll_full_entropy_and_shared_rank(self):
        import torch
        # First target ties at the maximum, second has two strictly larger logits.
        logits = torch.tensor([[[1., 1., 0.], [1., 1., 0.], [0., 0., 42.]]], dtype=torch.float16)
        ids = torch.tensor([[2, 0, 2]])
        result = compute_token_nll(logits, ids, [1, 2], 3, include_uncertainty=True)
        z = 2 * math.e + 1
        word = 2 * math.log(z) - 1
        entropy = math.log(z) - 2 * math.e / z
        metrics = paired_analysis.metric_values(result)
        self.assertAlmostEqual(metrics['word_nll'], word, places=6)
        self.assertAlmostEqual(metrics['token_normalized_nll'], word / 2, places=6)
        self.assertEqual(result['uncertainty']['token_target_ranks'], [1, 3])
        self.assertEqual(metrics['mean_token_target_rank'], 2)
        for k in ('mean_token_predictive_entropy', 'first_token_predictive_entropy',
                  'mean_subsequent_token_entropy'):
            self.assertAlmostEqual(metrics[k], entropy, places=6)
        single = compute_token_nll(logits, ids, [2], 3, include_uncertainty=True)
        self.assertIsNone(paired_analysis.metric_values(single)['mean_subsequent_token_entropy'])
