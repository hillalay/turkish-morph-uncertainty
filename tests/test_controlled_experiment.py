import copy
from contextlib import ExitStack
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import run_controlled_experiment as experiment
from scripts import build_controlled_dataset as controlled
from scripts.validate_dataset import ROOT, read_jsonl
from tests.test_token_nll import CharacterTokenizer, make_model
from turkish_llm_morphology.result_contract import NAFIE_VOCAB_SIZE

TEST_TMP = ROOT / '.cache/verification_tmp'
TEST_TMP.mkdir(parents=True, exist_ok=True)


def accepted_config():
    """Synthetic in-memory decisions; never written into project attestations."""
    config = json.loads(experiment.CONFIG.read_bytes())
    config['compute']['allowed_gpu_names'] = ['unit-test GPU']
    config['protocol'].update(status='accepted', primary_metric='word_nll',
        document_sha256=hashlib.sha256((ROOT / config['protocol']['path']).read_bytes().replace(b'\r\n', b'\n')).hexdigest(),
        reviewers=[{'reviewer': name, 'reviewed_at': '2026-12-19T12:00:00+00:00', 'decision': 'accepted'}
                   for name in ('Unit fixture A', 'Unit fixture B')])
    config['dataset_release'] = {'status': 'frozen', 'manifest_sha256': 'unit-test-manifest'}
    return config


class ControlledExperimentContractTests(unittest.TestCase):
    def test_real_default_configuration_remains_a_draft_with_no_human_decisions(self):
        config = json.loads(experiment.CONFIG.read_bytes())
        problems = experiment.config_problems(config)
        self.assertIn('Research protocol is still a draft', problems)
        self.assertIn('Dataset release has not been frozen', problems)
        self.assertEqual(config['protocol']['reviewers'], [])

    def test_accepted_config_requires_document_identity_distinct_reviewers_and_metric(self):
        config = accepted_config()
        self.assertEqual(experiment.config_problems(config), [])
        config['protocol']['document_sha256'] = 'stale'
        self.assertTrue(any('stale' in reason for reason in experiment.config_problems(config)))
        config = accepted_config()
        config['protocol']['reviewers'][1] = copy.deepcopy(config['protocol']['reviewers'][0])
        with self.assertRaisesRegex(ValueError, 'Repeated'):
            experiment.config_problems(config)
        config = accepted_config()
        config['protocol']['primary_metric'] = None
        self.assertIn('Primary metric decision is missing', experiment.config_problems(config))

    def test_review_dates_need_a_timezone(self):
        config = accepted_config()
        config['protocol']['reviewers'][0]['reviewed_at'] = '2026-12-19T12:00:00'
        with self.assertRaisesRegex(ValueError, 'timezone'):
            experiment.config_problems(config)

    def test_model_profile_and_reference_policy_cannot_be_silently_changed(self):
        for field in ('model_revision', 'profile', 'reference_policy'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                config = accepted_config()
                config['compute'][field] = 'different'
                experiment.config_problems(config)

    def test_unsafe_paths_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'within this repository'):
            experiment.workspace_path(ROOT.parent / 'outside')

    def test_sealing_does_not_invent_reviews_or_create_a_file_when_not_ready(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            output = Path(directory) / 'sealed.json'
            with patch.object(experiment, 'prepare', return_value=({}, [], [], {'blockers': ['240 pending']})):
                with self.assertRaisesRegex(ValueError, '240 pending'):
                    experiment.seal_config(experiment.CONFIG, output)
            self.assertFalse(output.exists())

    def test_sealing_binds_existing_content_without_overwriting_a_config(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            output = Path(directory) / 'sealed.json'
            prepared = (accepted_config(), [], [], {'blockers': [], 'manifest_sha256': 'test-existing-content'})
            with patch.object(experiment, 'prepare', return_value=prepared):
                experiment.seal_config(experiment.CONFIG, output)
                self.assertEqual(json.loads(output.read_bytes())['dataset_release'],
                                 {'status': 'frozen', 'manifest_sha256': 'test-existing-content'})
                with self.assertRaises(FileExistsError):
                    experiment.seal_config(experiment.CONFIG, output)

    def test_draft_inputs_stop_before_model_loading_or_creating_experiment_directory(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            output = Path(directory) / 'run'
            prepared = (accepted_config(), [], [], {'ready': False, 'blockers': ['240 pending']})
            with patch.object(experiment, 'prepare', return_value=prepared), patch.object(experiment, 'load_nafie') as loader:
                with self.assertRaisesRegex(ValueError, '240 pending'):
                    experiment.run_experiment(experiment.CONFIG, output)
                loader.assert_not_called()
            self.assertFalse(output.exists())

    def test_frozen_manifest_covers_mutable_review_decisions_as_well_as_data(self):
        hashes = experiment.input_hashes(controlled.OUTPUT)
        changed = dict(hashes, **{'review.json': 'a-different-review'})
        self.assertNotEqual(controlled.record_sha256(hashes), controlled.record_sha256(changed))

    def test_runtime_tokenizer_must_reproduce_exact_frozen_ids(self):
        record = read_jsonl(controlled.OUTPUT / 'dataset.jsonl')[0]
        with self.assertRaisesRegex(ValueError, 'frozen input IDs'):
            experiment.ensure_tokenizer_matches(CharacterTokenizer(), [record])


@unittest.skipUnless(importlib.util.find_spec('torch'), 'optional PyTorch is not installed')
class ControlledExperimentRunnerTests(unittest.TestCase):
    def setUp(self):
        self.records = read_jsonl(controlled.OUTPUT / 'dataset.jsonl')[:8]
        # CPU fixture inputs use its character tokenizer, not the real Nafie
        # tokenization saved in the candidate release.
        for record in self.records:
            record['tokenization'] = controlled.tokenize_record(CharacterTokenizer(), record['sample'])
        self.groups = controlled.comparison_groups(self.records)

    def run_fixture(self, output, *, references_pass=True, fail_main=False, interrupt=False, cuda=True, change_inputs=False):
        import torch
        model = make_model(NAFIE_VOCAB_SIZE, logits_dtype=torch.float16)
        config = accepted_config()
        readiness = {'ready': True, 'blockers': [], 'input_sha256': {},
                     'config_sha256': controlled.sha256(experiment.CONFIG)}
        prepared = (config, self.records, self.groups, readiness)
        original = experiment.evaluate_sample
        calls = []
        def score(*args, **kwargs):
            sample_id = args[2]['sample_id']
            calls.append(sample_id)
            if sample_id == self.records[0]['sample']['sample_id']:
                if interrupt:
                    raise KeyboardInterrupt()
                if fail_main:
                    raise RuntimeError('Synthetic per-sample failure')
            return original(*args, **kwargs)
        with ExitStack() as stack:
            stack.callback(torch.set_num_threads, torch.get_num_threads())
            torch.set_num_threads(1)
            stack.enter_context(patch.object(experiment, 'prepare', return_value=prepared))
            stack.enter_context(patch.object(experiment, 'load_nafie', return_value=(model, CharacterTokenizer(), {})))
            stack.enter_context(patch.object(experiment, 'ensure_tokenizer_matches'))
            stack.enter_context(patch.object(experiment, 'cuda_memory', return_value={}))
            stack.enter_context(patch.object(experiment, 'input_hashes', return_value={'changed': 'input'} if change_inputs else {}))
            stack.enter_context(patch.object(experiment, 'evaluate_sample', side_effect=score))
            # Uniform CPU logits cannot match real Nafie references. Only this
            # fixture replaces their comparison result; production constants stay untouched.
            stack.enter_context(patch.object(experiment.baseline, 'compare_references', return_value=[{'pass': references_pass}]))
            stack.enter_context(patch('torch.cuda.is_available', return_value=cuda))
            stack.enter_context(patch('torch.cuda.get_device_name', return_value='unit-test GPU'))
            stack.enter_context(patch('torch.cuda.set_device'))
            report = experiment.run_experiment(experiment.CONFIG, output)
        return report, calls

    def test_full_fixture_run_persists_v3_results_full_record_bindings_and_equal_csv(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            output = Path(directory) / 'run'
            report, calls = self.run_fixture(output)
            self.assertEqual(report['status'], 'ok', report.get('validation_error'))
            self.assertEqual(len(calls), 4 + len(self.records))
            self.assertEqual(report['coverage']['successful_count'], 8)
            rows = read_jsonl(output / 'results.jsonl')
            self.assertEqual(experiment.read_csv_rows(output / 'results.csv'), rows)
            self.assertEqual(rows[0]['controlled_record_sha256'], controlled.record_sha256(self.records[0]))
            self.assertEqual(len(read_jsonl(output / 'reference_controls.jsonl')), 4)

    def test_historical_reference_failure_stops_before_any_main_sample(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            output = Path(directory) / 'run'
            report, calls = self.run_fixture(output, references_pass=False)
            self.assertEqual(report['status'], 'error')
            self.assertEqual(len(calls), 4)
            self.assertEqual(read_jsonl(output / 'results.jsonl'), [])
            self.assertEqual(len(report['coverage']['not_attempted_sample_ids']), 8)
            self.assertFalse(report['reference_controls_passed'])

    def test_per_sample_failure_is_retained_without_hiding_other_samples(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            report, _ = self.run_fixture(Path(directory) / 'run', fail_main=True)
            self.assertEqual(report['status'], 'validation_failed')
            self.assertEqual(report['coverage']['computation_error_count'], 1)
            self.assertEqual(report['coverage']['successful_count'], 7)

    def test_interrupt_preserves_explicit_unattempted_coverage(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            report, calls = self.run_fixture(Path(directory) / 'run', interrupt=True)
            self.assertEqual(report['status'], 'interrupted')
            self.assertEqual(len(calls), 5)
            self.assertEqual(len(report['coverage']['not_attempted_sample_ids']), 8)

    def test_cpu_fallback_is_disabled_and_empty_results_are_explicit(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            report, calls = self.run_fixture(Path(directory) / 'run', cuda=False)
            self.assertEqual(report['status'], 'error')
            self.assertEqual(calls, [])
            self.assertEqual(report['coverage']['persisted_count'], 0)

    def test_changed_inputs_invalidate_an_otherwise_successful_run(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            report, _ = self.run_fixture(Path(directory) / 'run', change_inputs=True)
            self.assertEqual(report['status'], 'validation_failed')
            self.assertIn('changed during', report['validation_error'])

    def test_row_validator_rejects_duplicates_stale_records_and_config_mismatch(self):
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as directory:
            output = Path(directory) / 'run'
            report, _ = self.run_fixture(output)
            rows = read_jsonl(output / 'results.jsonl')
            identity = report['result_config']['evaluation_config_id']
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                experiment.validate_rows(rows + [rows[0]], self.records, identity)
            stale = copy.deepcopy(rows)
            stale[0]['controlled_record_sha256'] = 'stale'
            with self.assertRaisesRegex(ValueError, 'different controlled record'):
                experiment.validate_rows(stale, self.records, identity)
            with self.assertRaisesRegex(ValueError, 'identity'):
                experiment.validate_rows(rows, self.records, 'wrong config')
            other_tokenization = copy.deepcopy(self.records)
            other_tokenization[0]['tokenization']['token_count'] += 1
            rows[0]['controlled_record_sha256'] = controlled.record_sha256(other_tokenization[0])
            with self.assertRaisesRegex(ValueError, 'tokenization differs'):
                experiment.validate_rows(rows, other_tokenization, identity)


if __name__ == '__main__':
    unittest.main()
