"""Guard against confusing local repeatability with historical reproduction."""

import copy
import unittest

from scripts.characterize_baseline_drift import compare_rows


def records():
    return [{"sample_id": f"sample-{index}", "target": f"word-{index}",
             "sample_sha256": f"content-{index}", "status": "ok", "model_result": {
                 "status": "ok", "model_id": "fixture", "model_revision": "pinned",
                 "measurement_policy": "fixture", "evaluation_config_id": "fixture",
                 "tokenization_config": {}, "token_count": 1, "alignment": {},
                 "word_nll": float(index), "token_normalized_nll": float(index),
                 "token_logprobs": [-float(index)]}}
            for index in (1, 2)]


class BaselineDriftComparisonTests(unittest.TestCase):
    def setUp(self):
        self.original = records()
        self.expected = {row["sample_id"] for row in self.original}

    def compare(self, a, b):
        return compare_rows(self.original, a, b, self.expected)

    def test_exact_local_repeats_do_not_pass_historical_gate_after_drift(self):
        local = copy.deepcopy(self.original)
        for row in local:
            row["model_result"]["word_nll"] += 0.002
            row["model_result"]["token_normalized_nll"] += 0.002
            row["model_result"]["token_logprobs"][0] -= 0.002
        report = self.compare(local, copy.deepcopy(local))
        self.assertEqual(report["local_exact_result_match_count"], 2)
        self.assertEqual(report["historical_within_tolerance_count"], 0)
        self.assertAlmostEqual(report["max_absolute_word_nll_drift"], 0.002)

    def test_duplicate_or_missing_ids_cannot_create_a_complete_comparison(self):
        for invalid in (self.original[:1], [self.original[0], self.original[0]]):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "exactly once"):
                    self.compare(invalid, self.original)

    def test_changed_target_or_configuration_is_not_numeric_drift(self):
        for change in ("target", "evaluation_config_id"):
            a = copy.deepcopy(self.original)
            if change == "target":
                a[0][change] = "different word"
            else:
                a[0]["model_result"][change] = "different policy"
            report = self.compare(a, copy.deepcopy(a))
            self.assertEqual(report["structure_equal_count"], 1)
            self.assertEqual(report["historical_within_tolerance_count"], 1)
            self.assertEqual(report["local_exact_result_match_count"], 1)

    def test_failed_or_nonfinite_measurement_is_never_a_match(self):
        for mode in ("error", "infinite"):
            a = copy.deepcopy(self.original)
            if mode == "error":
                a[0].update(status="computation_error", model_result=None)
            else:
                a[0]["model_result"]["word_nll"] = float("inf")
            report = self.compare(a, copy.deepcopy(a))
            self.assertEqual(report["historical_within_tolerance_count"], 1)
            self.assertEqual(report["local_exact_result_match_count"], 1)
            self.assertIsNotNone(report["max_absolute_word_nll_drift"])


if __name__ == "__main__":
    unittest.main()
