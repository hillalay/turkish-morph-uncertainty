import copy
import csv
import io
import json
import unittest
from unittest.mock import patch

from scripts import build_controlled_dataset as controlled
from scripts.validate_dataset import ROOT, read_jsonl


class ControlledDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all_records = read_jsonl(controlled.OUTPUT / 'dataset.jsonl')
        families = {'main-n01', 'main-v01'}
        cls.fixture = [r for r in cls.all_records if r['design']['lemma_family_id'] in families]

    def setUp(self):
        self.records = copy.deepcopy(self.fixture)
        self.groups = controlled.comparison_groups(self.records)
        self.review = controlled.review_template(self.records, self.groups)

    def assert_invalid(self):
        with self.assertRaises(ValueError):
            controlled.validate_controlled(self.records, self.groups)

    def test_archived_240_candidates_have_complete_balanced_groups_and_no_approvals(self):
        groups = json.loads((controlled.OUTPUT / 'groups.json').read_bytes())
        review = json.loads((controlled.OUTPUT / 'review.json').read_bytes())
        controlled.validate_controlled(self.all_records, groups)
        controlled.validate_review(self.all_records, groups, review)
        stats = controlled.summary(self.all_records, groups)
        self.assertEqual((stats['sample_count'], stats['lemma_family_count'],
                          stats['comparison_group_count'], stats['contrast_count']), (240, 30, 60, 180))
        for pos in ('NOUN', 'VERB'):
            self.assertEqual([stats['pos_affix_counts'][f'{pos}:{count}'] for count in (1, 2, 3)], [30, 60, 30])
        self.assertTrue(all(entry['status'] == 'pending' for entry in review['samples']))
        with self.assertRaisesRegex(ValueError, 'Human review'):
            controlled.validate_review(self.all_records, groups, review, require_approved=True)

    def test_changed_prefix_ids_break_a_shared_context_even_if_counts_still_match(self):
        self.records[0]['tokenization']['prefix_token_ids'][0] += 1
        self.assert_invalid()

    def test_context_id_cannot_silently_name_another_prefix(self):
        self.records[0]['sample']['prefix'] = self.records[0]['sample']['prefix'].replace('Sabah', 'Akşam')
        self.assert_invalid()

    def test_incomplete_or_duplicate_group_membership_is_rejected(self):
        self.records.pop()
        self.assert_invalid()
        self.records = copy.deepcopy(self.fixture)
        self.records.append(copy.deepcopy(self.records[0]))
        self.assert_invalid()

    def test_reversed_or_missing_contrasts_are_rejected(self):
        contrast = self.groups[0]['contrasts'][0]
        contrast['lower_affix_sample_id'], contrast['higher_affix_sample_id'] = (
            contrast['higher_affix_sample_id'], contrast['lower_affix_sample_id'])
        self.assert_invalid()

    def test_possession_is_controlled_even_though_v1_core_features_omit_it(self):
        record = self.records[2]  # evime: P1sg + Dat
        sample = record['sample']
        selected = sample['morphological_analyses'][sample['selected_analysis_index']]
        selected['affixes'][0]['label'] = 'P2sg'
        self.assert_invalid()

    def test_changed_tags_length_or_token_counts_do_not_validate(self):
        for field, value in (('morpheme_ids', ['Noun', 'A3sg', 'Loc']), ('word_char_length', 999)):
            with self.subTest(field=field):
                self.records = copy.deepcopy(self.fixture)
                self.records[0]['design'][field] = value
                self.assert_invalid()
        self.records = copy.deepcopy(self.fixture)
        self.records[0]['tokenization']['token_count'] += 1
        self.assert_invalid()

    def test_mixed_dataset_versions_are_rejected(self):
        self.records[0]['dataset_version'] = 'other-version'
        self.assert_invalid()

    def test_two_different_family_ids_cannot_pseudoreplicate_one_lemma(self):
        for record in self.records[4:8]:
            record['design']['lemma_family_id'] = 'another-ev-family'
        self.assert_invalid()

    def test_changed_record_or_pair_manifest_invalidates_review(self):
        self.records[0]['design']['continuation_for_review'] += ' '
        with self.assertRaisesRegex(ValueError, 'Stale'):
            controlled.validate_review(self.records, self.groups, self.review)
        self.records = copy.deepcopy(self.fixture)
        self.groups[0]['contrasts'].pop()
        with self.assertRaisesRegex(ValueError, 'stale'):
            controlled.validate_review(self.records, self.groups, self.review)

    def test_approval_requires_an_explicit_name_and_timezone_aware_date(self):
        entry = self.review['samples'][0]
        entry['status'] = 'approved'
        with self.assertRaisesRegex(ValueError, 'reviewer'):
            controlled.validate_review(self.records, self.groups, self.review)
        entry['reviewer'] = 'Test reviewer (fixture only)'
        entry['reviewed_at'] = '2026-12-19T12:00:00'
        with self.assertRaisesRegex(ValueError, 'timezone'):
            controlled.validate_review(self.records, self.groups, self.review)
        entry['reviewed_at'] += '+00:00'
        controlled.validate_review(self.records, self.groups, self.review)

    def test_rejection_requires_reason_and_pending_does_not_imply_attestation(self):
        entry = self.review['samples'][0]
        entry.update(status='rejected', reviewer='Test fixture', reviewed_at='2026-12-19T12:00:00+00:00')
        with self.assertRaisesRegex(ValueError, 'reason'):
            controlled.validate_review(self.records, self.groups, self.review)
        entry.update(status='pending')
        with self.assertRaisesRegex(ValueError, 'attestation'):
            controlled.validate_review(self.records, self.groups, self.review)

    def csv_with(self, mutate):
        reader = csv.DictReader(io.StringIO(controlled.review_csv(self.records)))
        rows = list(reader)
        mutate(rows)
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=reader.fieldnames, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        return stream.getvalue()

    def test_blank_review_sheet_import_never_approves_samples(self):
        result = controlled.import_decisions(self.records, self.groups, self.review, controlled.review_csv(self.records))
        self.assertEqual(result, self.review)

    def test_import_only_accepts_explicit_decisions_and_preserves_source_rows(self):
        def approve(rows):
            rows[0].update(status='approved', reviewer='Test fixture', reviewed_at='2026-12-19T12:00:00+00:00', notes='Unit test only')
        result = controlled.import_decisions(self.records, self.groups, self.review, self.csv_with(approve))
        self.assertEqual(sum(entry['status'] == 'approved' for entry in result['samples']), 1)
        changed = self.csv_with(lambda rows: rows[0].update(target='başka'))
        with self.assertRaisesRegex(ValueError, 'content changed'):
            controlled.import_decisions(self.records, self.groups, self.review, changed)
        with self.assertRaisesRegex(ValueError, 'overwrite'):
            controlled.import_decisions(self.records, self.groups, result, controlled.review_csv(self.records))

    def test_missing_and_duplicate_review_rows_are_rejected(self):
        for mutate in (lambda rows: rows.pop(), lambda rows: rows.append(rows[0])):
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                controlled.import_decisions(self.records, self.groups, self.review, self.csv_with(mutate))

    def test_existing_output_or_outside_repository_cannot_be_overwritten(self):
        with patch.object(controlled, 'load_nafie_tokenizer') as loader:
            with self.assertRaisesRegex(ValueError, 'already exists'):
                controlled.run(controlled.PLAN, ROOT / 'data/pilot')
            with self.assertRaisesRegex(ValueError, 'within the repository'):
                controlled.run(controlled.PLAN, ROOT.parent / 'outside-test')
            loader.assert_not_called()

    def test_plan_refuses_duplicate_lemma_families_and_inconsistent_template_text(self):
        plan = json.loads(controlled.PLAN.read_bytes())
        plan['families'].append(copy.deepcopy(plan['families'][0]))
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            controlled.plan_seeds(plan)
        plan = json.loads(controlled.PLAN.read_bytes())
        plan['families'][1]['contexts'][0]['prefix'] = 'Başka bir gün '
        with self.assertRaisesRegex(ValueError, 'different texts'):
            controlled.plan_seeds(plan)


if __name__ == '__main__':
    unittest.main()
