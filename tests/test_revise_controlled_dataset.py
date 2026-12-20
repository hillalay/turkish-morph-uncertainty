import copy
import csv
import io
import json
import unittest

from scripts import build_controlled_dataset as controlled
from scripts import revise_controlled_dataset as revision
from scripts.shared_controlled_review import merge_partial


class ReviewMigrationTests(unittest.TestCase):
    def setUp(self):
        self.old = [r for r in controlled.read_jsonl(revision.SOURCE / 'dataset.jsonl')
                    if r['sample']['lemma'] == 'köy']
        self.groups = controlled.comparison_groups(self.old)
        self.review = controlled.review_template(self.old, self.groups)
        entries = json.loads((revision.SOURCE / 'review.json').read_bytes())['samples']
        by_id = {e['sample_id']: e for e in entries}
        self.review['samples'] = [by_id[e['sample_id']] for e in self.review['samples']]
        self.new = copy.deepcopy(self.old)
        for record in self.new:
            record['dataset_version'] = 'test-revision'

    def migrate(self):
        return revision.migrate(self.old, self.groups, self.review, self.new,
                                controlled.comparison_groups(self.new))

    def test_only_version_changes_rebind_all_decisions_including_rejection(self):
        migrated = self.migrate()
        self.assertEqual(migrated['dataset_version'], 'test-revision')
        self.assertEqual(migrated['samples'][-1]['status'], 'rejected')
        for old, new in zip(self.review['samples'], migrated['samples']):
            self.assertNotEqual(old['sample_sha256'], new['sample_sha256'])
            self.assertEqual(dict(old, sample_sha256=new['sample_sha256']), new)

    def test_continuation_alone_invalidates_approvals_and_rejection(self):
        for record in self.new[4:]:
            record['design']['continuation_for_review'] = 'gittim.'
        migrated = self.migrate()
        self.assertEqual(migrated['samples'][4:], controlled.review_template(
            self.new, self.groups)['samples'][4:])
        evidence = controlled.read_jsonl(revision.SOURCE / 'analyses.jsonl')
        packet = revision.packet(self.new, evidence, migrated)
        self.assertEqual(len(list(csv.DictReader(io.StringIO(packet['pending.csv'])))), 4)
        self.assertIn('Kö_Noun_Abbrv', packet['review_packet.md'])
        self.assertEqual(merge_partial(self.new, self.groups, migrated, packet['pending.csv']), migrated)

    def test_membership_change_invalidates_even_unchanged_group_peers(self):
        self.new[0]['sample']['sample_id'] = 'replacement'
        migrated = self.migrate()
        self.assertNotEqual(migrated['groups_sha256'], self.review['groups_sha256'])
        self.assertEqual([e['status'] for e in migrated['samples'][:4]], ['pending'] * 4)
        self.assertEqual(migrated['samples'][4]['status'], 'approved')

    def test_changed_token_id_is_not_a_reviewed_record(self):
        self.new[0]['tokenization']['target_token_ids'][0] += 1
        self.assertEqual(self.migrate()['samples'][0]['status'], 'pending')

    def test_stale_review_or_group_hash_cannot_be_migrated(self):
        for target, key in [(self.review, 'groups_sha256'), (self.review['samples'][0], 'sample_sha256')]:
            with self.subTest(key=key):
                original = target[key]
                target[key] = '0' * 64
                with self.assertRaises(ValueError):
                    self.migrate()
                target[key] = original

    def test_reusing_version_is_rejected(self):
        self.new = self.old
        with self.assertRaisesRegex(ValueError, 'new dataset version'):
            self.migrate()

    def test_revision_matches_archived_evidence_and_pending_packet(self):
        root = controlled.ROOT
        release = root / 'data/main/controlled_v2_dukkan_koy_revision'
        packet_dir = root / 'data/review_batches/controlled_v2_dukkan_koy_revision'
        previous = json.loads((revision.SOURCE / 'review.json').read_bytes())
        records = controlled.read_jsonl(release / 'dataset.jsonl')
        groups = json.loads((release / 'groups.json').read_bytes())
        migrated = revision.migrate(
            controlled.read_jsonl(revision.SOURCE / 'dataset.jsonl'),
            json.loads((revision.SOURCE / 'groups.json').read_bytes()), previous, records, groups)
        expected = {f'{group}-f{i}' for group in ('main-n16-c01', 'main-n16-c02', 'main-n07-c02')
                    for i in range(1, 5)}
        self.assertEqual(len(records), 240)
        self.assertEqual({r['sample_id'] for r in migrated['samples'] if r['status'] != 'approved'}, expected)
        self.assertTrue(all(e['status'] == 'pending' for e in migrated['samples'] if e['sample_id'] in expected))
        evidence = controlled.read_jsonl(release / 'analyses.jsonl')
        for name, content in revision.packet(records, evidence, migrated).items():
            self.assertEqual((packet_dir / name).read_bytes(), content.encode('utf-8'))
        # Replay the separately preserved joint review against the original migration.
        decisions = (packet_dir / 'hilal_decisions.csv').read_text(encoding='utf-8-sig')
        replayed = merge_partial(records, groups, migrated, decisions)
        live = json.loads((release / 'review.json').read_bytes())
        controlled.validate_review(records, groups, live, require_approved=True)
        self.assertEqual(replayed, live)
        self.assertEqual({e['sample_id'] for e in live['samples'] if e['reviewer'] == 'Hilal Ay'}, expected)
        carried = {e['sample_id']: e for e in migrated['samples'] if e['sample_id'] not in expected}
        self.assertEqual(carried, {e['sample_id']: e for e in live['samples'] if e['sample_id'] in carried})
