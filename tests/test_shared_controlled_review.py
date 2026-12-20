import copy
import csv
import io
import json
import unittest

from scripts import build_controlled_dataset as controlled
from scripts import shared_controlled_review as shared


class SharedReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = controlled.read_jsonl(controlled.OUTPUT / 'dataset.jsonl')
        cls.groups = json.loads((controlled.OUTPUT / 'groups.json').read_bytes())

    def csv_for(self, records, *, reviewer=None):
        reader = csv.DictReader(io.StringIO(controlled.review_csv(records)))
        rows = list(reader)
        if reviewer:
            for row in rows:
                row.update(status='approved', reviewer=reviewer, reviewed_at='2026-12-19T12:00:00+00:00', notes='Synthetic unit-test decision only')
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=reader.fieldnames, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        return stream.getvalue()

    def test_split_preserves_whole_families_and_balances_people_and_pos(self):
        assignments = shared.batches(self.records)
        ceren, hilal = assignments['ceren'], assignments['hilal']
        self.assertEqual((len(ceren), len(hilal)), (120, 120))
        self.assertEqual(sum(r['sample']['pos'] == 'NOUN' for r in ceren), 64)
        self.assertEqual(sum(r['sample']['pos'] == 'NOUN' for r in hilal), 56)
        self.assertFalse({r['design']['lemma_family_id'] for r in ceren} & {r['design']['lemma_family_id'] for r in hilal})
        self.assertEqual(len({r['sample']['sample_id'] for rows in assignments.values() for r in rows}), 240)

    def test_blank_partial_batches_preserve_pending_state(self):
        previous = controlled.review_template(self.records, self.groups)
        batch = shared.batches(self.records)['ceren']
        self.assertEqual(shared.merge_partial(self.records, self.groups, previous, self.csv_for(batch)), previous)

    def test_two_explicit_partial_batches_preserve_each_others_real_decisions(self):
        # Synthetic names/times exist only in memory; project review.json is never written.
        previous = controlled.review_template(self.records, self.groups)
        batches = shared.batches(self.records)
        first = shared.merge_partial(self.records, self.groups, previous, self.csv_for(batches['ceren'], reviewer='Unit fixture A'))
        self.assertEqual(sum(r['status'] == 'approved' for r in first['samples']), 120)
        both = shared.merge_partial(self.records, self.groups, first, self.csv_for(batches['hilal'], reviewer='Unit fixture B'))
        self.assertEqual(sum(r['status'] == 'approved' for r in both['samples']), 240)
        self.assertEqual({r['reviewer'] for r in both['samples']}, {'Unit fixture A', 'Unit fixture B'})
        self.assertEqual(first['samples'][:8], both['samples'][:8])

    def test_stale_or_conflicting_partial_sheet_is_rejected(self):
        previous = controlled.review_template(self.records, self.groups)
        batch = shared.batches(self.records)['ceren']
        approved = shared.merge_partial(self.records, self.groups, previous, self.csv_for(batch, reviewer='Unit fixture A'))
        with self.assertRaisesRegex(ValueError, 'overwrite'):
            shared.merge_partial(self.records, self.groups, approved, self.csv_for(batch))
        text = self.csv_for(batch).replace('main-n01-c01-f1', 'unknown-id', 1)
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            shared.merge_partial(self.records, self.groups, previous, text)
        text = self.csv_for(batch).replace('eve,', 'başka,', 1)
        with self.assertRaisesRegex(ValueError, 'content changed'):
            shared.merge_partial(self.records, self.groups, previous, text)

    def test_attention_is_a_note_not_an_approval_or_automatic_rejection(self):
        _, assignment = shared.build_artifacts(controlled.OUTPUT)
        self.assertEqual(assignment['ai_attention_count'], 24)
        self.assertEqual(assignment['human_decisions_created'], 0)
        self.assertEqual(assignment['status'], 'assigned_not_human_approved')

    def test_empty_partial_sheet_is_rejected(self):
        previous = controlled.review_template(self.records, self.groups)
        text = self.csv_for(self.records).splitlines()[0] + '\n'
        with self.assertRaisesRegex(ValueError, 'at least one'):
            shared.merge_partial(self.records, self.groups, previous, text)


if __name__ == '__main__':
    unittest.main()
