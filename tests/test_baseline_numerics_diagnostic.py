"""Failure safety for diagnostics that change process-global CUDA settings."""

from contextlib import ExitStack, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import diagnose_baseline_numerics as diagnostic


class BaselineNumericsDiagnosticSafetyTests(unittest.TestCase):
    def test_existing_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            marker = output / "diagnostic.json"
            marker.write_text("preserve existing evidence", encoding="utf-8")
            with patch.object(diagnostic.baseline, "load_nafie") as loader:
                with self.assertRaises(FileExistsError):
                    diagnostic.diagnose(output)
            self.assertEqual(marker.read_text(encoding="utf-8"), "preserve existing evidence")
            loader.assert_not_called()

    def test_unavailable_cuda_records_failure_without_loading_model(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "diagnostic"
            with patch("torch.cuda.is_available", return_value=False):
                with patch.object(diagnostic.baseline, "load_nafie") as loader:
                    report = diagnostic.diagnose(output)
            self.assertEqual(report["status"], "error")
            self.assertIn("no CPU fallback", report["error"]["message"])
            self.assertEqual(report["changed_protected_files"], [])
            self.assertEqual(json.loads((output / "diagnostic.json").read_text(encoding="utf-8")), report)
            loader.assert_not_called()

    def test_unexpected_scoring_failure_restores_reduction_flag(self):
        import torch

        archive = diagnostic.ROOT / "experiments/experiment_001_nafie_morphology/results.jsonl"
        archived = {r["sample_id"]: r["model_result"] for r in diagnostic.baseline.read_jsonl(archive)}
        saved_flag = torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction
        observations = []

        def evaluate(model, tokenizer, sample, config):
            flag = torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction
            observations.append(flag)
            if len(observations) == 21:  # Last condition changes the global flag.
                self.assertFalse(flag)
                raise ValueError("scoring failed after changing reduction flag")
            return archived[sample["sample_id"]]

        try:
            torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction = True
            with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
                stack.enter_context(patch("torch.cuda.is_available", return_value=True))
                stack.enter_context(patch("torch.cuda.get_device_name", return_value="fixture GPU"))
                stack.enter_context(patch("torch.cuda.get_device_capability", return_value=(8, 9)))
                stack.enter_context(patch.object(diagnostic.baseline, "load_nafie", return_value=(object(), object(), {})))
                stack.enter_context(patch.object(diagnostic.baseline, "evaluate_sample", side_effect=evaluate))
                stack.enter_context(redirect_stdout(io.StringIO()))
                report = diagnostic.diagnose(Path(directory) / "diagnostic")
                self.assertEqual(report["status"], "error")
                self.assertEqual(report["error"]["type"], "ValueError")
                self.assertTrue(torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction)
                self.assertEqual(report["changed_protected_files"], [])
        finally:
            torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction = saved_flag


if __name__ == "__main__":
    unittest.main()
