"""Real design regressions. All metric values in these tests are synthetic."""

from collections import Counter
import copy
import csv
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from scripts import analyze_controlled_pairs as core
from scripts import analyze_supplementary_pairs as extra
from scripts import paired_analysis as shared

SUPPLEMENT = extra.supplement.OUTPUT
TMP = shared.controlled.ROOT / '.cache/verification_tmp'
TMP.mkdir(parents=True, exist_ok=True)


def synthetic_rows(records):
    """Test-only numbers with opposing context effects, no model or experiment."""
    rows = []
    for record in records:
        d = record['design']
        delta = (1 if d['comparison_id'].endswith('-a') else -3) * int(d['matched_pair_id'][1:])
        value = 100 + (delta if d['role'] == 'higher' else 0)
        entropies = [3, value / 20]
        rows.append(dict(sample_id=record['sample']['sample_id'], status='ok', model_result={
            'word_nll': value, 'token_normalized_nll': value / 2,
            'uncertainty': dict(token_predictive_entropies=entropies,
                                mean_token_predictive_entropy=sum(entropies) / 2,
                                mean_token_target_rank=value)}))
    return rows


class CohortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core_records, cls.groups = core.load_inputs(core.CANDIDATE)
        cls.core_design = core.design_pairs(cls.core_records, cls.groups)
        cls.records, cls.manifest = extra.load_inputs(SUPPLEMENT)
        cls.design = extra.design_pairs(cls.records, cls.manifest)

    def test_nfc_code_points_exclude_measured_space(self):
        self.assertEqual(shared.character_length('ko\u0308ye'), 4)
        self.assertEqual(shared.character_length('dükkanlarıma'), 12)
        self.assertEqual(shared.describe_target(self.records[0])['char_length'], 9)
        self.assertEqual(shared.describe_target(self.records[0])['internal_boundaries'], [4])

    def test_signed_fields_and_joint_matching(self):
        left, right = self.core_records[:2]
        positive, negative = shared.pair_fields(left, right), shared.pair_fields(right, left)
        for key in ('char_length_difference', 'token_count_difference', 'affix_count_difference'):
            self.assertEqual(positive[key], -negative[key])
        self.assertLess(negative['char_length_difference'], 0)
        self.assertFalse(negative['joint_match'])
        self.assertTrue(all(r['joint_match'] and r['affix_count_difference'] == 1 for r in self.design))

    def test_core_regression_and_unique_denominators(self):
        summary = shared.design_summary(self.core_records, self.core_design, 'lemma_family_id')
        self.assertEqual([summary[k] for k in ('contrasts', 'distinct_units', 'character_length_matches',
                                              'token_count_matches', 'joint_matches', 'higher_longer')],
                         [180, 30, 10, 88, 0, 170])
        self.assertEqual(summary['by_pos']['NOUN']['contrasts'], 120)
        self.assertEqual(summary['by_pos']['VERB']['contrasts'], 60)
        self.assertEqual(summary['matches']['character_length_match']['distinct_units'], 5)
        self.assertEqual(summary['matches']['token_count_match']['distinct_units'], 24)
        self.assertEqual(len(summary['by_contrast_type']), 6)
        self.assertEqual(summary['by_token_transition']['1->2']['contrasts'], 92)
        self.assertEqual(summary['by_affix_transition']['2->3']['contrasts'], 90)
        expanded = shared.metric_rows(self.core_design, [])
        self.assertEqual(len(expanded), 180 * len(shared.METRICS))
        with self.assertRaisesRegex(ValueError, 'Duplicate contrast'):
            shared.design_summary(self.core_records, expanded, 'lemma_family_id')

    def test_manifest_identity_and_contexts_survive_reordering(self):
        self.assertEqual(extra.design_pairs(self.records[::-1], self.manifest[::-1]), self.design)
        self.assertEqual(Counter(r['matched_pair_id'] for r in self.design),
                         Counter({pid: 2 for pid in extra.supplement.PAIR_POS}))
        self.assertEqual(len({r[role + '_lemma'] for role in ('lower', 'higher') for r in self.design}), 70)
        for a, b in zip(self.design[::2], self.design[1::2]):
            self.assertNotEqual(a['lower_lemma_family_id'], a['higher_lemma_family_id'])
            self.assertNotEqual(a['context_template_id'], b['context_template_id'])
            self.assertEqual(a['human_review_status'], 'approved')
            for role in ('lower', 'higher'):
                self.assertEqual(a[role + '_target'], b[role + '_target'])
                self.assertNotEqual(a[role + '_sample_id'], b[role + '_sample_id'])

    def test_reject_missing_duplicate_or_modified_context(self):
        with self.assertRaises(ValueError):
            extra.design_pairs(self.records[:-1], self.manifest)
        for broken in (self.manifest[:-1], self.manifest[1:] + self.manifest[1:2],
                       [dict(self.manifest[0], human_review_status='pending')] + self.manifest[1:]):
            with self.assertRaises(ValueError):
                extra.design_pairs(self.records, broken)
        for key, value in [('prefix', 'Başka bir '), ('target', 'başka'), ('lemma', self.records[4]['sample']['lemma'])]:
            bad = copy.deepcopy(self.records)
            bad[0]['sample'][key] = value
            with self.assertRaises(ValueError):
                extra.design_pairs(bad, self.manifest)

    def test_internal_boundary_sensitivity(self):
        self.assertEqual(Counter(r['internal_token_boundary_match'] for r in self.core_design),
                         {None: 36, False: 122, True: 22})
        self.assertEqual(Counter(r['matched_pair_id'] for r in self.design if r['internal_token_boundary_match']),
                         {pid: 2 for pid in ('V03', 'V04', 'V08', 'V12', 'V14', 'V15', 'V17')})
        bad = copy.deepcopy(self.records)
        spans = bad[0]['tokenization']['alignment']['target_token_char_spans']
        spans[0][1] += 1
        spans[1][0] += 1
        with self.assertRaisesRegex(ValueError, 'boundary'):
            extra.design_pairs(bad, self.manifest)

    def test_reject_mixed_cohorts(self):
        with self.assertRaises(ValueError):
            core.summarize_pairs(shared.metric_rows(self.design, []))
        with self.assertRaises(ValueError):
            extra.summarize_pairs(shared.metric_rows(self.core_design, []))
        with self.assertRaisesRegex(ValueError, 'unknown'):
            shared.metric_rows(self.core_design, synthetic_rows(self.records))

    def test_synthetic_context_means_bootstrap_and_pos_separation(self):
        pairs = extra.pair_differences(self.records, self.manifest, synthetic_rows(self.records))
        report = extra.summarize_pairs(pairs)
        self.assertEqual(report['method']['protocol_status'], 'proposed')
        self.assertEqual(report['method']['bootstrap_repetitions'], 5000)
        self.assertEqual(report['method']['seed'], 20261213)
        self.assertEqual(report['method']['confidence'], .95)
        self.assertFalse(report['method']['significance_tests'])
        noun, verb = [r for r in report['summaries'] if r['metric'] == 'word_nll']
        self.assertEqual(noun['pair_means']['N01'], -1)
        self.assertEqual([noun['complete_pair_count'], verb['complete_pair_count']], [18, 17])
        self.assertEqual([noun['mean_difference'], verb['mean_difference']], [-9.5, -9])
        self.assertEqual(extra.summarize_pairs(pairs[::-1]), report)

    def test_draws_sample_whole_pair_ids_with_replacement(self):
        with patch.object(extra.random.Random, 'choices', side_effect=[['N01'] * 2, ['N02'] * 2]) as draws:
            interval = extra.matched_interval({'N01': 0, 'N02': 8}, repetitions=2, seed=7, confidence=.5)
            self.assertEqual(interval, [2, 6])
            draws.assert_called_with(['N01', 'N02'], k=2)
        self.assertIsNone(extra.matched_interval({'N01': 0}, repetitions=2, seed=7, confidence=.5))
        for bad in (dict(repetitions=0), dict(seed=True), dict(confidence=1)):
            with self.assertRaises(ValueError):
                extra.summarize_pairs([], **bad)

    def test_synthetic_incomplete_pairs_are_excluded_with_reasons(self):
        rows = synthetic_rows(self.records)
        rows[4].update(status='computation_error', model_result=None)
        pairs = shared.metric_rows(self.design, rows[1:])
        noun = extra.summarize_pairs(pairs, repetitions=10)['summaries'][0]
        self.assertEqual(noun['complete_pair_count'], 16)
        self.assertEqual(noun['excluded_incomplete_pairs'],
                         {'N01': {'N01-a': 'not_attempted'}, 'N02': {'N02-a': 'measurement_error'}})
        self.assertEqual(noun['mean_difference'], -10.5)
        empty = extra.summarize_pairs([])['summaries'][0]
        self.assertEqual(empty['context_status_counts'], {'missing_context': 36})
        self.assertIsNone(empty['percentile_interval'])
        self.assertIsNone(empty['mean_difference'])

    def test_synthetic_two_token_dependencies_and_first_entropy_diagnostic(self):
        rows = synthetic_rows(self.records)
        pairs = shared.metric_rows(self.design, rows)
        self.assertEqual(shared.entropy_diagnostic(pairs)['max_absolute_difference'], 0)
        delta = {r['metric']: r['difference'] for r in pairs if r['comparison_id'] == 'N01-a'}
        self.assertEqual(delta['word_nll'], delta['token_normalized_nll'] * 2)
        self.assertAlmostEqual(delta['mean_subsequent_token_entropy'], delta['mean_token_predictive_entropy'] * 2)
        rows[0]['model_result']['uncertainty']['token_predictive_entropies'][0] += .25
        check = shared.entropy_diagnostic(shared.metric_rows(self.design, rows))
        self.assertEqual(check['nonzero_differences'], {'N01-a': -.25})

    def test_hash_and_review_replay_reject_changes(self):
        with tempfile.TemporaryDirectory(dir=TMP) as tmp:
            path = Path(tmp) / 'copy'
            shutil.copytree(SUPPLEMENT, path)
            review = json.loads((path / 'review.json').read_bytes())
            review['samples'][0]['notes'] += ' changed'
            (path / 'review.json').write_text(json.dumps(review), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                extra.input_hashes(path)
            with self.assertRaisesRegex(ValueError, 'human review'):
                extra.load_inputs(path)
            inputs = Path(tmp) / 'core'
            shutil.copytree(core.CANDIDATE, inputs)
            (inputs / 'groups.json').write_text('[]', encoding='utf-8')
            with patch.object(core, 'CANDIDATE', inputs), self.assertRaisesRegex(ValueError, 'SHA-256'):
                core.analyze_design(Path(tmp) / 'out')

    def test_synthetic_interrupted_archive_checks_manifest_and_result_bindings(self):
        # No scores. A single failed row exercises the real archive reader and
        # both disjoint ID spaces. Historical controls are isolated in this test.
        exp = shared.experiment
        with tempfile.TemporaryDirectory(dir=TMP) as tmp:
            root = Path(tmp)
            run = root / 'synthetic'
            run.mkdir()
            hashes = extra.input_hashes(SUPPLEMENT)
            release = dict(status='candidate', manifest_sha256=exp.record_sha256(hashes))
            controls = [dict(sample_id=f'test-{i}') for i in range(4)]
            refs = [dict(c, model_result=dict(evaluation_config_id='synthetic')) for c in controls]
            rows = [dict(sample_id=self.records[0]['sample']['sample_id'], status='computation_error',
                         controlled_record_sha256=exp.record_sha256(self.records[0]),
                         model_result=None, error={'message': 'test only'})]
            meta = dict(status='interrupted', reference_controls_passed=True,
                        config=dict(dataset_dir=str(SUPPLEMENT), dataset_release=release),
                        readiness=dict(input_sha256=hashes), result_config=dict(evaluation_config_id='synthetic'),
                        coverage=exp.validate_rows(rows, self.records, 'synthetic'))

            def persist():
                for name, content in [('results.jsonl', shared.controlled.jsonl(rows)),
                                      ('results.csv', exp.csv_rows(rows)),
                                      ('reference_controls.jsonl', shared.controlled.jsonl(refs))]:
                    (run / name).write_text(content, encoding='utf8', newline='\n')
                meta['output_sha256'] = {k: shared.controlled.sha256(run / k) for k in shared.RESULT_FILES}
                (run / 'metadata.json').write_text(json.dumps(meta), encoding='utf8')

            persist()
            with self.assertRaisesRegex(ValueError, 'Frozen input'):
                extra.analyze(run, root / 'out', figures=False)
            release['status'] = 'frozen'  # disposable synthetic journal only
            persist()
            with (patch.object(exp.baseline, 'preflight', return_value=controls),
                  patch.object(exp, 'validate_result_records'),
                  patch.object(exp.baseline, 'compare_references', return_value=[{'pass': True}])):
                report = extra.analyze(run, root / 'out', figures=False)
            self.assertEqual(report['measurement_coverage']['computation_error_count'], 1)
            self.assertEqual(report['summaries'][0]['complete_pair_count'], 0)
            rows[0]['controlled_record_sha256'] = exp.record_sha256(self.core_records[0])
            persist()
            with self.assertRaisesRegex(ValueError, 'different controlled record'):
                extra.analyze(run, root / 'bad', figures=False)

    def test_published_design_hashes_and_approved_inputs(self):
        reports = shared.controlled.ROOT / 'results/analysis/cohort_design_v1'
        for name, dataset in [('controlled', core.CANDIDATE), ('supplementary', SUPPLEMENT)]:
            output = reports / name
            meta = json.loads((output / 'analysis_metadata.json').read_bytes())
            self.assertEqual(meta['mode'], 'design_only')
            self.assertEqual(meta['cohort_id'], dataset.name)
            self.assertEqual(set(meta['output_sha256']), {p.name for p in output.iterdir()} - {'analysis_metadata.json'})
            for path, hashes in [(dataset, meta['input_sha256']), (output, meta['output_sha256']),
                                 (shared.controlled.ROOT, meta['supporting_sha256'])]:
                for key, value in hashes.items():
                    self.assertEqual(shared.controlled.sha256(path / key), value, key)

    def test_design_rebuilds_and_output_hashes(self):
        with tempfile.TemporaryDirectory(dir=TMP) as tmp:
            for label, size, build in [('core', 180, core.analyze_design),
                                       ('extra', 70, lambda out, **kw: extra.analyze(None, out, **kw))]:
                left, right = Path(tmp) / label, Path(tmp) / (label + '-repeat')
                for directory in (left, right):
                    report = build(directory, figures=False)
                    self.assertEqual(report['mode'], 'design_only')
                    self.assertNotIn('summaries', report)
                    with (directory / 'design_pairs.csv').open(encoding='utf8') as f:
                        self.assertEqual(len(list(csv.DictReader(f))), size)
                for path in left.iterdir():
                    self.assertEqual(path.read_bytes(), (right / path.name).read_bytes())
                metadata = json.loads((left / 'analysis_metadata.json').read_bytes())
                for name, sha in metadata['output_sha256'].items():
                    self.assertEqual(shared.controlled.sha256(left / name), sha)
                self.assertFalse(metadata['model_inference_performed'])

    @unittest.skipUnless(importlib.util.find_spec('matplotlib'), 'requires plotting extra')
    def test_synthetic_measured_exports(self):
        with tempfile.TemporaryDirectory(dir=TMP) as tmp:
            # Isolate reporting from archive validation, never persist a release decision.
            metadata = dict(status='ok', readiness=dict(input_sha256=extra.input_hashes(SUPPLEMENT)),
                            config=dict(dataset_dir=SUPPLEMENT, dataset_release=dict(manifest_sha256='synthetic')),
                            output_sha256={name: 'synthetic' for name in shared.RESULT_FILES})
            root = Path(tmp)
            run = root / 'synthetic'
            run.mkdir()
            (run / 'metadata.json').write_text('{}', encoding='utf-8')
            fixture = (self.records, self.manifest, synthetic_rows(self.records), metadata, {'synthetic': True})
            with patch.object(shared, 'verified_run', return_value=fixture):
                report = extra.analyze(run, root / 'out', repetitions=10)
            self.assertEqual(report['shared_prefix_entropy']['compared'], 70)
            self.assertEqual(report['design']['contrasts'], 70)
            self.assertTrue((root / 'out/units_word_nll.svg').is_file())
            self.assertTrue((root / 'out/paired_word_nll.png').is_file())
            self.assertNotIn(b'\r', (root / 'out/matching.svg').read_bytes())


if __name__ == '__main__':
    unittest.main()
