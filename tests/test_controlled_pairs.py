import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import analyze_controlled_pairs as analysis
from scripts import build_controlled_dataset as controlled
from scripts import run_controlled_experiment as experiment

TEST_TMP = controlled.ROOT / '.cache/verification_tmp'
TEST_TMP.mkdir(parents=True, exist_ok=True)


class PairAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.records = controlled.read_jsonl(controlled.OUTPUT / 'dataset.jsonl')[:16]
        self.groups = controlled.comparison_groups(self.records)
        self.rows = []
        for record in self.records:
            sample, design = record['sample'], record['design']
            first = design['lemma_family_id'] == 'main-n01'
            effect = (1 if design['comparison_group_id'].endswith('c01') else 3) if first else 10
            index = controlled.FORMS.index(design['form_id'])
            value = effect * index
            count = record['tokenization']['token_count']
            entropies = [5.0] + [4.0] * (count - 1)
            # Deliberately minimal synthetic metric fixture: no empirical Nafie
            # results, protocol attestations or human review artifacts are made.
            self.rows.append({'sample_id': sample['sample_id'], 'status': 'ok', 'model_result': {
                'word_nll': value, 'token_normalized_nll': value / count,
                'uncertainty': {'token_predictive_entropies': entropies,
                                'mean_token_predictive_entropy': sum(entropies) / count,
                                'mean_token_target_rank': 10.0}}})

    def pairs(self):
        return analysis.pair_differences(self.records, self.groups, self.rows)

    def selected(self, report):
        return next(row for row in report['summaries'] if row['contrast_type'] == 'number_without_possession'
                    and row['metric'] == 'word_nll' and row['stratum'] == 'all')

    def test_higher_minus_lower_then_contexts_within_root_and_equal_root_weights(self):
        report = analysis.summarize_pairs(self.pairs(), repetitions=100)
        row = self.selected(report)
        self.assertEqual(row['family_means'], {'main-n01': 2, 'main-n02': 10})
        self.assertEqual(row['mean_difference'], 6)
        self.assertEqual(row['planned_pair_count'], 4)
        self.assertEqual(row['complete_family_count'], 2)

    def test_missing_context_excludes_incomplete_root_and_keeps_coverage(self):
        self.rows.pop(0)
        row = self.selected(analysis.summarize_pairs(self.pairs(), repetitions=100))
        self.assertEqual(row['planned_pair_count'], 4)
        self.assertEqual(row['complete_family_count'], 1)
        self.assertEqual(row['mean_difference'], 10)
        self.assertIn('main-n01', row['excluded_incomplete_families'])
        self.assertEqual(row['pair_status_counts']['not_attempted'], 1)
        self.assertIsNone(row['percentile_95_interval'])

    def test_measurement_failure_is_separate_from_not_attempted(self):
        self.rows[0]['status'] = 'computation_error'
        self.rows[0]['model_result'] = None
        row = self.selected(analysis.summarize_pairs(self.pairs(), repetitions=100))
        self.assertEqual(row['pair_status_counts']['measurement_error'], 1)

    def test_single_token_subsequent_entropy_remains_undefined_not_zero(self):
        undefined = [row for row in self.pairs() if row['status'] == 'undefined_for_single_token']
        self.assertTrue(undefined)
        self.assertTrue(all(row['metric'] == 'mean_subsequent_token_entropy' and row['difference'] is None for row in undefined))

    def test_first_entropy_is_zero_difference_in_shared_context_fixture(self):
        values = [row['difference'] for row in self.pairs() if row['metric'] == 'first_token_predictive_entropy']
        self.assertTrue(values and all(value == 0 for value in values))

    def test_bootstrap_is_deterministic_and_does_not_depend_on_other_metrics(self):
        pairs = self.pairs()
        left = analysis.summarize_pairs(pairs, repetitions=100, seed=44)
        right = analysis.summarize_pairs(pairs, repetitions=100, seed=44)
        self.assertEqual(left, right)
        nll_only = analysis.summarize_pairs([row for row in pairs if row['metric'] == 'word_nll'], repetitions=100, seed=44)
        self.assertEqual(self.selected(left), self.selected(nll_only))

    def test_constant_root_differences_produce_a_degenerate_interval(self):
        pairs = self.pairs()
        for row in pairs:
            if row['status'] == 'ok':
                row['difference'] = 3.0
        row = self.selected(analysis.summarize_pairs(pairs, repetitions=100))
        self.assertEqual(row['percentile_95_interval'], [3.0, 3.0])

    def test_invalid_bootstrap_parameters_and_duplicate_ids_are_rejected(self):
        for repetitions in (0, -1, True):
            with self.assertRaises(ValueError):
                analysis.summarize_pairs(self.pairs(), repetitions=repetitions)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            analysis.pair_differences(self.records, self.groups, self.rows + [self.rows[0]])

    def test_nonfinite_metrics_are_rejected(self):
        self.rows[0]['model_result']['word_nll'] = float('nan')
        with self.assertRaisesRegex(ValueError, 'finite'):
            self.pairs()

    def test_active_or_reference_failed_experiment_is_not_eligible(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            path = Path(directory)
            for status, passed, message in (('running', True, 'finished'), ('error', False, 'reference')):
                (path / 'metadata.json').write_text(json.dumps({'status': status, 'reference_controls_passed': passed}), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, message):
                    analysis.load_verified_run(path)

    def test_synthetic_archive_end_to_end_and_tampered_csv_rejection(self):
        from tests.test_controlled_experiment import ControlledExperimentRunnerTests
        fixture = ControlledExperimentRunnerTests()
        fixture.setUp()
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as temporary:
            root = Path(temporary)
            run, inputs, output = root / 'run', root / 'inputs', root / 'analysis'
            metadata, _ = fixture.run_fixture(run)
            self.assertEqual(metadata['status'], 'ok')
            inputs.mkdir()
            records, groups = fixture.records, fixture.groups
            review = controlled.review_template(records, groups)
            for entry in review['samples']:
                entry.update(status='approved', reviewer='Synthetic test only', reviewed_at='2026-12-19T12:00:00+00:00')
            # All synthetic attestations stay in this disposable test directory.
            artifacts = {'dataset.jsonl': controlled.jsonl(records), 'groups.json': controlled.json_text(groups),
                         'review.json': controlled.json_text(review), 'review_sheet.csv': controlled.review_csv(records),
                         'analyses.jsonl': '', 'summary.json': '{"synthetic_fixture": true}\n',
                         'metadata.json': '{"synthetic_fixture": true}\n'}
            for name, content in artifacts.items():
                (inputs / name).write_text(content, encoding='utf-8', newline='\n')
            hashes = experiment.input_hashes(inputs)
            metadata['config']['dataset_dir'] = str(inputs)
            metadata['config']['dataset_release'] = {'status': 'frozen', 'manifest_sha256': experiment.record_sha256(hashes)}
            metadata['readiness']['input_sha256'] = hashes
            (run / 'metadata.json').write_text(controlled.json_text(metadata), encoding='utf-8', newline='\n')
            # Production comparison rejects the uniform CPU reference scores.
            with self.assertRaisesRegex(ValueError, 'original tolerance'):
                analysis.load_verified_run(run)
            with patch.object(experiment.baseline, 'compare_references', return_value=[{'pass': True}]):
                report = analysis.analyze(run, output, repetitions=100, figures=False)
                self.assertEqual(report['measurement_coverage']['successful_count'], 8)
                self.assertTrue((output / 'pair_differences.csv').stat().st_size > 100)
                self.assertEqual(report['method']['analysis_role'], 'exploratory_parameter_override')
                provenance = json.loads((output / 'analysis_metadata.json').read_bytes())
                self.assertFalse(provenance['model_inference_performed'])
                with (run / 'results.csv').open('a', encoding='utf-8') as stream:
                    stream.write('tampered\n')
                with self.assertRaisesRegex(ValueError, 'SHA-256'):
                    analysis.load_verified_run(run)

    def test_unreviewed_real_inputs_are_rejected_even_if_an_output_claims_success(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            path = Path(directory)
            for name in ('results.jsonl', 'reference_controls.jsonl'):
                (path / name).write_text('', encoding='utf-8')
            (path / 'results.csv').write_text(experiment.csv_rows([]), encoding='utf-8')
            hashes = experiment.input_hashes(controlled.OUTPUT)
            metadata = {'status': 'ok', 'reference_controls_passed': True,
                        'config': {'dataset_dir': str(controlled.OUTPUT),
                                   'dataset_release': {'status': 'frozen', 'manifest_sha256': experiment.record_sha256(hashes)}},
                        'readiness': {'input_sha256': hashes},
                        'output_sha256': {name: controlled.sha256(path / name) for name in ('results.jsonl', 'results.csv', 'reference_controls.jsonl')}}
            (path / 'metadata.json').write_text(json.dumps(metadata), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Human review'):
                analysis.load_verified_run(path)

    @unittest.skipUnless(importlib.util.find_spec('matplotlib'), 'optional plotting extra is not installed')
    def test_plots_export_three_metric_figures_in_both_formats(self):
        report = analysis.summarize_pairs(self.pairs(), repetitions=100)
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            output = Path(directory)
            names = analysis.plot_summary(output, report)
            self.assertEqual(len(names), 6)
            self.assertTrue(all((output / name).stat().st_size > 100 for name in names))


if __name__ == '__main__':
    unittest.main()
