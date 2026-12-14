import importlib.util
import json
import shutil
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from scripts import analyze_results as analysis
from scripts import explore_results as eda


class CorrelationTests(unittest.TestCase):
    def test_perfect_positive_negative_and_tied_spearman(self):
        for slope in (1, -1):
            rows = [{"x": value, "y": slope * value + 2} for value in (1, 1, 3, 4)]
            for metric in eda.pair_correlations(rows, "x", "y").values():
                self.assertAlmostEqual(metric["value"], slope)
                self.assertEqual(metric["n"], 4)
        self.assertEqual(eda.average_ranks([7, 2, 7, 5]), [3.5, 1, 3.5, 2])
        rows = [{"x": x, "y": y} for x, y in ((1, 1), (2, 3), (3, 2), (4, 4))]
        self.assertAlmostEqual(eda.pair_correlations(rows, "x", "y")["spearman"]["value"], 0.8)

    def test_undefined_values_have_pair_counts_and_reasons(self):
        base = [{"x": value, "y": value * 2} for value in range(4)]
        fixtures = (
            (base[:2], "insufficient_observations", 2, 0),
            ([{"x": 1, "y": row["y"]} for row in base], "constant_variable", 4, 0),
            ([*base, {"x": None, "y": 2}], "missing_values", 4, 1),
        )
        for rows, reason, n, missing in fixtures:
            with self.subTest(reason=reason):
                for cell in eda.pair_correlations(rows, "x", "y").values():
                    self.assertEqual(cell, {"n": n, "missing_count": missing, "value": None, "reason": reason})


class ArchivedPilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records, cls.archived, cls.hashes, _ = eda.load_verified_table(
            analysis.DEFAULT_OUTPUT, analysis.baseline.SPRINT2_OUTPUT
        )
        cls.report = eda.correlations(eda.analysis_groups(cls.records))

    def test_subgroup_counts_and_constant_token_count(self):
        self.assertEqual(self.report["group_counts"], {
            "overall": 40, "noun": 20, "verb": 20, "single_token": 31, "multi_token": 9,
        })
        results = [row for row in self.report["results"] if row["group"] in ("single_token", "multi_token")
                   and "token_count" in (row["x"], row["y"])]
        self.assertEqual(len(results), 32)
        self.assertTrue(all(row["reason"] == "constant_variable" and row["value"] is None for row in results))

    def test_prefix_members_and_single_multi_token_checks(self):
        report = eda.prefix_analysis(self.records, self.archived)
        repeated = report["repeated_groups"]
        expected = Counter(row["prefix"] for row in self.records)
        self.assertEqual({group["prefix"]: group["sample_count"] for group in repeated},
                         {prefix: count for prefix, count in expected.items() if count > 1})
        self.assertEqual(len(repeated), 6)
        for group in repeated:
            self.assertTrue(group["prefix"].endswith(" "))
            self.assertTrue(group["first_token_entropy_exact_match"])
            self.assertEqual(group["prefix_token_id_equality"],
                             {"status": "inferred_from_alignment", "raw_token_ids_available": False})
        checks = report["target_token_checks"]
        self.assertEqual(checks["single_token_mean_first_mismatch_ids"], [])
        self.assertEqual(checks["single_token_non_null_subsequent_ids"], [])
        self.assertEqual(checks["multi_token_subsequent_minus_first"]["count"], 9)
        missing = [dict(row) for row in self.records]
        next(row for row in missing if row["is_single_token"] is False)["mean_subsequent_token_entropy"] = None
        altered = eda.prefix_analysis(missing, self.archived)["target_token_checks"]
        self.assertEqual(altered["multi_token_subsequent_minus_first"]["count"], 8)

    def test_lemma_groups_retain_the_actual_inflected_forms(self):
        report = eda.lemma_analysis(self.records)
        self.assertEqual(len(report["families"]), 10)
        self.assertEqual(sum(group["sample_count"] for group in report["families"]), 40)
        gel = next(group for group in report["families"] if group["lemma"] == "gel")
        self.assertEqual(gel["distinct_targets"], ["geldik", "geldim", "gelmedik", "gelmedim"])
        self.assertEqual(gel["metrics"]["word_nll"]["count"], 4)

    def test_tampered_analysis_table_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in self.hashes:
                shutil.copyfile(analysis.DEFAULT_OUTPUT / name, root / name)
            with (root / "analysis_dataset.csv").open(mode="ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                eda.load_verified_table(root, analysis.baseline.SPRINT2_OUTPUT)


@unittest.skipUnless(importlib.util.find_spec("matplotlib"), "install the optional analysis dependencies")
class PlotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records, _, cls.hashes, _ = eda.load_verified_table(
            analysis.DEFAULT_OUTPUT, analysis.baseline.SPRINT2_OUTPUT
        )
        cls.report = eda.correlations(eda.analysis_groups(cls.records))

    def test_observation_coordinates_bars_and_rank_rugs_match_the_table(self):
        from scripts import plot_pilot_eda as plots

        for _, (x, y, title) in plots.SCATTERS.items():
            with self.subTest(chart=title):
                fig = plots.scatter_figure(self.records, x, y, title)
                self.addCleanup(plots.plt.close, fig)
                vertices = Counter(tuple(point) for artist in fig.axes[0].collections for point in artist.get_offsets())
                self.assertEqual(vertices, Counter((row[x], row[y]) for row in self.records))
        box = plots.box_figure(self.records, "Ek sayısı ve öngörü belirsizliği")
        self.addCleanup(plots.plt.close, box)
        self.assertEqual(sum(len(artist.get_offsets()) for artist in box.axes[0].collections), len(self.records))

        pos = plots.pos_affix_figure(self.records, "Sözcük türü ve ek sayısı")
        self.addCleanup(plots.plt.close, pos)
        expected_bars = Counter((row["pos"], row["affix_count"]) for row in self.records)
        self.assertEqual([rectangle.get_height() for rectangle in pos.axes[0].patches],
                         [expected_bars[pos, count] for pos in ("NOUN", "VERB") for count in (1, 2, 3)])

        rank = plots.rank_figure(self.records, "Hedef token sıraları")
        self.addCleanup(plots.plt.close, rank)
        self.assertEqual(rank.axes[0].get_xscale(), "log")
        values = Counter(value for line in rank.axes[0].lines for value in line.get_xdata())
        self.assertEqual(values, Counter(row["mean_token_target_rank"] for row in self.records))

    def test_exports_glyphs_matrices_and_provenance_without_model(self):
        from matplotlib import font_manager
        from matplotlib.ft2font import FT2Font
        from scripts import plot_pilot_eda as plots

        glyphs = FT2Font(font_manager.findfont("DejaVu Sans")).get_charmap()
        self.assertTrue(all(ord(char) in glyphs for char in "çÇğĞıİöÖşŞüÜ"))
        matrix = plots.matrix_figure(self.report, "pearson")
        self.addCleanup(plots.plt.close, matrix)
        coefficient = next(row["value"] for row in self.report["results"] if row["group"] == "overall"
                           and row["method"] == "pearson" and row["x"] == "affix_count"
                           and row["y"] == "mean_token_predictive_entropy")
        self.assertEqual(matrix.axes[0].images[0].get_array()[0, 5], coefficient)
        self.assertTrue(matrix.axes[3].images[0].get_array().mask[2, 0])

        with tempfile.TemporaryDirectory() as directory, patch.object(analysis.baseline, "load_nafie") as model:
            root = Path(directory)
            for name in self.hashes:
                shutil.copyfile(analysis.DEFAULT_OUTPUT / name, root / name)
            result = eda.explore(root, analysis.baseline.SPRINT2_OUTPUT)
            model.assert_not_called()
            self.assertEqual(result["source_analysis_sha256"], self.hashes)
            self.assertEqual(len(list((root / "figures").glob("*.svg"))), 11)
            self.assertEqual(len(list((root / "figures").glob("*.png"))), 11)
            self.assertEqual(result, json.loads((root / "analysis_metadata.json").read_bytes()))
            for name, digest in result["output_sha256"].items():
                self.assertEqual(analysis.baseline.sha256(root / name), digest)
            png = root / "figures" / "pos_affix_distribution.png"
            self.assertTrue(png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            svg = (root / "figures" / "pos_affix_distribution.svg").read_text(encoding="utf-8")
            self.assertIn("Sözcük türü", svg)
            self.assertIn("<path", svg)


if __name__ == "__main__":
    unittest.main()
