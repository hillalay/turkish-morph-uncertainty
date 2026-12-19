import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import analyze_results as analysis
from scripts import run_morphology_baseline as baseline


class DescriptiveStatisticsTests(unittest.TestCase):
    def test_inclusive_quartiles_and_sample_standard_deviation(self):
        summary = analysis.describe_metric([4, 1, None, 3, 2])
        self.assertEqual(summary["count"], 4)
        self.assertEqual(summary["mean"], 2.5)
        self.assertEqual(summary["median"], 2.5)
        self.assertAlmostEqual(summary["sample_stddev"], (5 / 3) ** 0.5)
        self.assertEqual((summary["min"], summary["q1"], summary["q3"], summary["max"], summary["iqr"]),
                         (1, 1.75, 3.25, 4, 1.5))

    def test_singleton_and_empty_statistics(self):
        singleton = analysis.describe_metric([7, None])
        self.assertEqual(singleton["count"], 1)
        self.assertIsNone(singleton["sample_stddev"])
        self.assertEqual((singleton["q1"], singleton["q3"], singleton["iqr"]), (7, 7, 0))
        empty = analysis.describe_metric([None])
        self.assertEqual(empty.pop("count"), 0)
        self.assertTrue(all(value is None for value in empty.values()))
        self.assertEqual(analysis.descriptive_statistics([])["overall"]["sample_count"], 0)

    def test_subsequent_entropy_uses_only_tokens_after_the_first(self):
        sample = {
            "sample_id": "sample", "prefix": "Örnek ", "target": "ağaç",
            "lemma": "ağaç", "pos": "NOUN", "affix_count": 1,
        }
        measurement = {
            "status": "ok", "model_result": {
                "token_count": 3, "word_nll": 3, "token_normalized_nll": 1,
                "uncertainty": {"token_predictive_entropies": [1, 2, 4],
                                "mean_token_predictive_entropy": 7 / 3, "mean_token_target_rank": 2},
            },
        }
        record, = analysis.prepare_records([sample], {"sample": measurement})
        self.assertEqual(record["word_char_length"], 4)
        self.assertEqual(record["prefix"], "Örnek ")
        self.assertEqual(record["first_token_predictive_entropy"], 1)
        self.assertEqual(record["mean_subsequent_token_entropy"], 3)
        self.assertFalse(record["is_single_token"])


class AnalyzeResultsIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = baseline.preflight()
        cls.rows = baseline.read_jsonl(baseline.SPRINT2_OUTPUT / "results.jsonl")
        cls.metadata = json.loads((baseline.SPRINT2_OUTPUT / "metadata.json").read_bytes())

    def save_experiment(self, directory, rows, *, csv_rows=None, **updates):
        directory.mkdir()
        (directory / "results.jsonl").write_bytes(
            "".join(baseline.encode(row) + "\n" for row in rows).encode("utf-8")
        )
        baseline.write_results_csv(csv_rows if csv_rows is not None else rows, directory / "results.csv",
                                   include_uncertainty=True)
        hashes = {name: baseline.sha256(directory / name) for name in analysis.RESULT_FILES}
        (directory / "metadata.json").write_bytes(json.dumps(
            {**self.metadata, **updates, "output_sha256": hashes}, ensure_ascii=False,
        ).encode("utf-8"))

    def test_archived_analysis_is_deterministic_and_uses_no_model(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(baseline, "load_nafie") as load:
            output = Path(directory) / "analysis"
            validation = analysis.analyze(baseline.OUTPUT, baseline.SPRINT2_OUTPUT, output)
            first = {path.name: path.read_bytes() for path in output.iterdir()}
            analysis.analyze(baseline.OUTPUT, baseline.SPRINT2_OUTPUT, output)
            self.assertEqual(first, {path.name: path.read_bytes() for path in output.iterdir()})
            load.assert_not_called()
            with (output / "analysis_dataset.csv").open(encoding="utf-8", newline="") as stream:
                table = list(csv.DictReader(stream))
            self.assertEqual(len(table), 40)
            self.assertEqual(tuple(table[0]), analysis.ANALYSIS_FIELDS)
            self.assertTrue(all(row["mean_subsequent_token_entropy"] == ""
                                for row in table if row["is_single_token"] == "true"))
            stats = json.loads(first["descriptive_statistics.json"])
            self.assertEqual(stats["overall"]["metrics"]["mean_subsequent_token_entropy"]["count"], 9)
            self.assertEqual(stats["distributions"]["single_token_count"], 31)
            self.assertEqual(len(stats["distributions"]["repeated_textual_prefixes"]), 6)
            comparison = validation["nll_comparison"]
            self.assertTrue(comparison["all_samples_match"])
            self.assertEqual(len(comparison["samples"]), 40)
            self.assertTrue(all(counts == {"matched": 40, "mismatched": 0, "unavailable": 0}
                                for counts in comparison["by_metric"].values()))

    def test_partial_run_retains_failed_and_unattempted_samples(self):
        rows = copy.deepcopy(self.rows[:-1])
        alignment = rows[-1]
        error = {"code": "TARGET_ALIGNMENT_FAILED", "message": "fixture alignment error"}
        alignment.update(status="alignment_error", alignment_check={
            "status": "alignment_error", "alignment": None, "error": error,
        }, error=error)
        alignment["model_result"].update(
            status="alignment_error", error=error, **dict.fromkeys(
                ("alignment", "uncertainty", *baseline.METRICS),
            )
        )
        rows[-2].update(status="computation_error", model_result=None,
                        error={"type": "RuntimeError", "message": "fixture computation error"})
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / "source", Path(directory) / "analysis"
            self.save_experiment(source, rows, status="validation_failed", successful_count=37,
                                 failed_count=2, alignment_error_count=1, computation_error_count=1,
                                 not_attempted_count=1)
            validation = analysis.analyze(baseline.OUTPUT, source, output)
            coverage = validation["experiment_002"]["coverage"]
            self.assertEqual(coverage["not_attempted_sample_ids"], [self.rows[-1]["sample_id"]])
            self.assertEqual([row["status"] for row in coverage["failed_samples"]],
                             ["computation_error", "alignment_error"])
            self.assertEqual(coverage["successful_count"], 37)
            with (output / "analysis_dataset.csv").open(encoding="utf-8", newline="") as stream:
                table = list(csv.DictReader(stream))
            self.assertEqual(len(table), 40)
            self.assertTrue(all(row["word_nll"] == "" for row in table[-3:]))
            counts = validation["nll_comparison"]["by_metric"]["word_nll"]
            self.assertEqual(counts, {"matched": 37, "mismatched": 0, "unavailable": 3})

    def test_tampered_outputs_and_csv_disagreement_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tampered = root / "tampered"
            self.save_experiment(tampered, self.rows)
            with (tampered / "results.csv").open(mode="ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "output SHA-256"):
                analysis.load_experiment(tampered, self.samples, include_uncertainty=True)

            disagrees = root / "disagrees"
            self.save_experiment(disagrees, self.rows, csv_rows=list(reversed(self.rows)))
            with self.assertRaisesRegex(ValueError, "CSV/JSONL equality"):
                analysis.load_experiment(disagrees, self.samples, include_uncertainty=True)

    def test_duplicate_ids_and_inconsistent_metadata_config_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            duplicate = root / "duplicate"
            self.save_experiment(duplicate, [*self.rows[:-1], self.rows[0]])
            with self.assertRaisesRegex(ValueError, "duplicate or unknown"):
                analysis.load_experiment(duplicate, self.samples, include_uncertainty=True)

            wrong_config = root / "wrong-config"
            config = {**self.metadata["result_config"], "evaluation_config_id": "wrong"}
            self.save_experiment(wrong_config, self.rows, result_config=config)
            with self.assertRaisesRegex(ValueError, "configuration does not match"):
                analysis.load_experiment(wrong_config, self.samples, include_uncertainty=True)

    def test_output_cannot_overlap_sources(self):
        with self.assertRaisesRegex(ValueError, "must be separate"):
            analysis.analyze(baseline.OUTPUT, baseline.SPRINT2_OUTPUT, baseline.SPRINT2_OUTPUT / "analysis")

    def test_startup_failure_marks_all_samples_as_not_attempted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "startup-failure"
            self.save_experiment(source, [], status="error", successful_count=0, failed_count=0,
                                 not_attempted_count=40, tokenization_config=None, result_config=None)
            validation = analysis.analyze(baseline.OUTPUT, source, root / "analysis")
            check = validation["experiment_002"]
            self.assertIsNone(check["evaluation_config_id"])
            self.assertEqual(len(check["coverage"]["not_attempted_sample_ids"]), 40)
            self.assertEqual(check["coverage"]["failed_samples"], [])
            self.assertEqual(validation["nll_comparison"]["by_metric"]["word_nll"]["unavailable"], 40)


if __name__ == "__main__":
    unittest.main()
