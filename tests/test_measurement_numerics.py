"""Independent numerical checks for the existing scoring engine."""

import importlib.util
import math
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from tests.test_token_nll import make_model, tokenization_config
from turkish_llm_morphology.result_contract import NAFIE_VOCAB_SIZE
from turkish_llm_morphology.token_nll import compute_token_nll, evaluate_sample


SMALL_VOCAB_ABS_TOL = 1e-6
ENTROPY_CEILING_TOL = 1e-5
# A fixture-specific budget for accumulated FP32 log-softmax reduction error
# across 65,536 weights, including the measured CPU/CUDA difference of 3.55e-5.
FULL_VOCAB_LOGPROB_TOL = 5e-5


def full_vocabulary_entropy_tolerance(entropy):
    # If a common log-normalizer error shifts log p by d, H becomes
    # exp(d) * (H - d). Allow its perturbation plus FP32 entropy reduction.
    delta = FULL_VOCAB_LOGPROB_TOL
    return math.expm1(delta) * entropy + math.exp(delta) * delta + ENTROPY_CEILING_TOL


def reference_score(logits, target):
    """Binary64 reference using Python math and sorted logits, without Torch reductions."""
    peak = max(logits)
    shifted = [value - peak for value in logits]
    weights = [math.exp(value) for value in shifted]
    normalizer = math.fsum(weights)
    log_normalizer = math.log(normalizer)
    entropy = math.fsum(
        (weight / normalizer) * (log_normalizer - offset)
        for weight, offset in zip(weights, shifted, strict=True)
    )
    rank = sorted(logits, reverse=True).index(logits[target]) + 1
    return shifted[target] - log_normalizer, entropy, rank


def full_vocabulary_fixture():
    import torch

    vocab_size = NAFIE_VOCAB_SIZE
    logits = torch.zeros((1, 6, vocab_size), dtype=torch.float16)
    logits[0, 0, 0] = 20  # Before the first causal scoring row.
    # Scoring rows 1–4 are uniform, concentrated, tied and extreme.
    logits[0, 2].fill_(-12)
    logits[0, 2, 7] = 8
    logits[0, 3].fill_(-4)
    logits[0, 3, 5:7] = 6
    logits[0, 4, 0] = 65504
    logits[0, 4, -1] = -65504
    logits[0, 5, 0] = 24  # The final target's own row is unused.
    ids = torch.tensor([[10, 11, 12, 7, 6, vocab_size - 1]])
    return logits, ids, [2, 3, 4, 5]


class PrefixTokenizer:
    is_fast = True
    all_special_ids = []
    pieces = ("X", " a", " b", " c", "d")
    encodings = {"X": [0], "X a": [0, 1], "X b": [0, 2], "X cd": [0, 3, 4]}

    def __call__(self, text, *, return_offsets_mapping=False, **settings):
        ids = self.encodings[text]
        encoded = {"input_ids": ids}
        if return_offsets_mapping:
            offsets = []
            start = 0
            for token_id in ids:
                stop = start + len(self.pieces[token_id])
                offsets.append((start, stop))
                start = stop
            encoded["offset_mapping"] = offsets
        return encoded

    def decode(self, ids, **settings):
        return "".join(self.pieces[token_id] for token_id in ids)


@unittest.skipUnless(importlib.util.find_spec("torch"), "optional PyTorch environment is not installed")
class MeasurementNumericsTests(unittest.TestCase):
    def assert_scores(self, result, expected, *, full_vocabulary=False):
        logprobs, entropies, ranks = zip(*expected, strict=True)
        logprob_tol = FULL_VOCAB_LOGPROB_TOL if full_vocabulary else SMALL_VOCAB_ABS_TOL
        entropy_tolerances = [
            full_vocabulary_entropy_tolerance(entropy) if full_vocabulary else SMALL_VOCAB_ABS_TOL
            for entropy in entropies
        ]
        uncertainty = result["uncertainty"]
        self.assertEqual(result["token_count"], len(expected))
        for field, actual_values, expected_values, tolerances in (
            ("logprob", result["token_logprobs"], logprobs, [logprob_tol] * len(expected)),
            ("entropy", uncertainty["token_predictive_entropies"], entropies, entropy_tolerances),
        ):
            for index, (actual, value, tolerance) in enumerate(
                zip(actual_values, expected_values, tolerances, strict=True)
            ):
                with self.subTest(metric=field, index=index):
                    self.assertAlmostEqual(actual, value, delta=tolerance)
        self.assertEqual(uncertainty["token_target_ranks"], list(ranks))
        expected_nll = -math.fsum(logprobs)
        for field, actual, value, tolerance in (
            ("word_nll", result["word_nll"], expected_nll, len(expected) * logprob_tol),
            ("token_normalized_nll", result["token_normalized_nll"], expected_nll / len(expected), logprob_tol),
            ("mean_token_predictive_entropy", uncertainty["mean_token_predictive_entropy"],
             math.fsum(entropies) / len(expected), math.fsum(entropy_tolerances) / len(expected)),
        ):
            with self.subTest(metric=field):
                self.assertAlmostEqual(actual, value, delta=tolerance)
        self.assertEqual(uncertainty["mean_token_target_rank"], math.fsum(ranks) / len(expected))

    def assert_full_vocabulary(self, logits, ids, indices, result):
        expected = [
            reference_score(logits[0, position - 1].tolist(), int(ids[0, position]))
            for position in indices
        ]
        self.assert_scores(result, expected, full_vocabulary=True)
        metrics = result["uncertainty"]
        self.assertEqual(metrics["vocab_size"], NAFIE_VOCAB_SIZE)
        self.assertEqual(metrics["token_target_ranks"], [1, 1, 1, NAFIE_VOCAB_SIZE])
        for entropy in metrics["token_predictive_entropies"]:
            self.assertTrue(0 <= entropy <= math.log(NAFIE_VOCAB_SIZE) + ENTROPY_CEILING_TOL)
        self.assertAlmostEqual(metrics["token_predictive_entropies"][0], math.log(NAFIE_VOCAB_SIZE),
                               delta=ENTROPY_CEILING_TOL)
        self.assertEqual(metrics["token_predictive_entropies"][-1], 0.0)
        self.assertEqual(result["token_logprobs"][-1], -131008.0)

    def assert_nll_unchanged(self, logits, ids, indices, result):
        nll_only = compute_token_nll(logits, ids, indices, NAFIE_VOCAB_SIZE)
        self.assertEqual(nll_only, {key: value for key, value in result.items() if key != "uncertainty"})

    def test_cpu_full_vocabulary_matches_float64_reference(self):
        logits, ids, indices = full_vocabulary_fixture()
        result = compute_token_nll(logits, ids, indices, NAFIE_VOCAB_SIZE, include_uncertainty=True)
        self.assert_full_vocabulary(logits, ids, indices, result)
        self.assert_nll_unchanged(logits, ids, indices, result)

    def test_cuda_full_vocabulary_matches_cpu_and_float64_reference(self):
        import torch

        if not torch.cuda.is_available():
            self.skipTest("Real CUDA device unavailable")
        logits, ids, indices = full_vocabulary_fixture()
        cuda_logits, cuda_ids = logits.to("cuda"), ids.to("cuda")
        cpu = compute_token_nll(logits, ids, indices, NAFIE_VOCAB_SIZE, include_uncertainty=True)
        gpu = compute_token_nll(cuda_logits, cuda_ids, indices, NAFIE_VOCAB_SIZE, include_uncertainty=True)
        torch.cuda.synchronize()
        self.assert_full_vocabulary(logits, ids, indices, gpu)
        self.assert_nll_unchanged(cuda_logits, cuda_ids, indices, gpu)
        cpu_values = list(zip(cpu["token_logprobs"], cpu["uncertainty"]["token_predictive_entropies"],
                              cpu["uncertainty"]["token_target_ranks"], strict=True))
        self.assert_scores(gpu, cpu_values, full_vocabulary=True)

    def test_same_tokenized_prefix_shares_first_entropy_across_different_targets(self):
        import torch

        tokenizer = PrefixTokenizer()
        model = make_model(vocab_size=5)
        first = [0, 3, 1, -1, -2]
        after_c = [0, 0, 0, -3, 2]

        def forward(*, input_ids, **kwargs):
            # A row depends on the token just consumed. The final row is deliberately different.
            rows = {0: first, 3: after_c}
            logits = [rows.get(token, [10, 0, 0, 0, 0]) for token in input_ids[0].tolist()]
            return SimpleNamespace(logits=torch.tensor([logits], dtype=torch.float16))

        observed = []
        with patch.object(model, "forward", side_effect=forward) as mocked_forward:
            for target, target_ids in (("a", [1]), ("b", [2]), ("cd", [3, 4])):
                sample = {"sample_id": target, "prefix": "X ", "target": target}
                result = evaluate_sample(model, tokenizer, sample, tokenization_config(), include_uncertainty=True)
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["alignment"]["target_token_indices"], list(range(1, len(target_ids) + 1)))
                expected = [reference_score(first, target_ids[0])]
                if len(target_ids) == 2:
                    expected.append(reference_score(after_c, target_ids[1]))
                self.assert_scores(result, expected)
                observed.append(result)

        self.assertEqual([call.kwargs["input_ids"][0].tolist() for call in mocked_forward.call_args_list],
                         [[0, 1], [0, 2], [0, 3, 4]])
        first_entropies = [result["uncertainty"]["token_predictive_entropies"][0] for result in observed]
        self.assertEqual(first_entropies, [first_entropies[0]] * 3)
        self.assertNotEqual(observed[-1]["uncertainty"]["token_predictive_entropies"][1], first_entropies[0])
        self.assertEqual([result["uncertainty"]["token_target_ranks"][0] for result in observed], [1, 2, 4])
        self.assertEqual(len({result["token_logprobs"][0] for result in observed}), 3)
