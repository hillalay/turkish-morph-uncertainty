from collections import Counter
import copy
import json
import unittest

from scripts import build_length_matched_supplement as supplement


class SupplementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        release = supplement.OUTPUT
        cls.records = supplement.core.read_jsonl(release / 'dataset.jsonl')
        cls.evidence = supplement.core.read_jsonl(release / 'analyses.jsonl')
        cls.pairs = json.loads((release / 'matched_pairs.json').read_bytes())
        cls.review = json.loads((release / 'review.json').read_bytes())
        cls.plan = json.loads(supplement.PLAN.read_bytes())
        cls.decision = json.loads(supplement.DECISION.read_bytes())

    def test_disjoint_cross_lemma_design_and_context_membership(self):
        seeds, _ = supplement.plan_seeds(self.plan)
        self.assertEqual(len(self.records), 140)
        self.assertEqual(len({s['sample_id'] for s in seeds}), 140)
        self.assertEqual(len({s['lemma'] for s in seeds}), 70)
        self.assertEqual(Counter(r['pos'] for r in self.pairs), {'NOUN': 36, 'VERB': 34})
        self.assertEqual(Counter(r['matched_pair_id'] for r in self.pairs),
                         {pid: 2 for pid in supplement.PAIR_POS})
        ids = [p[f'{role}_sample_id'] for p in self.pairs for role in supplement.ROLES]
        self.assertEqual(ids, [s['sample_id'] for s in seeds])
        families = {}
        for seed, record in zip(seeds, self.records):
            supplement.validator().validate(record)
            sample, design = record['sample'], record['design']
            for key in ('sample_id', 'prefix', 'lemma', 'target', 'pos'):
                self.assertEqual(sample[key], seed[key])
            family = design['lemma_family_id']
            self.assertEqual(families.setdefault(sample['lemma'], family), family)
            self.assertEqual(design['word_char_length'], len(sample['target']))
            self.assertEqual(design['morpheme_ids'], seed['morphemes'])
        self.assertEqual(len(set(families.values())), 70)
        with self.assertRaises(ValueError):
            supplement.core.validate_controlled(self.records, self.pairs)

    def test_real_offsets_and_sensitivity_coverage(self):
        hits = Counter()
        for row, low, high in zip(self.pairs, self.records[::2], self.records[1::2]):
            self.assertEqual(row['affix_transition'], [2, 3])
            self.assertTrue(row['character_length_match'] and row['token_count_match'])
            self.assertEqual(low['tokenization']['prefix_token_ids'], high['tokenization']['prefix_token_ids'])
            boundaries = []
            for record in (low, high):
                tokens = record['tokenization']
                self.assertEqual(len(tokens['target_token_ids']), 2)
                spans = tokens['alignment']['target_token_char_spans']
                boundary = spans[0][1] - len(record['sample']['prefix'])
                self.assertEqual(record['design']['internal_token_boundary'], boundary)
                boundaries.append(boundary)
            self.assertEqual(row['internal_token_boundary_match'], boundaries[0] == boundaries[1])
            if row['internal_token_boundary_match']:
                hits[row['matched_pair_id']] += 1
        self.assertEqual(hits, {pid: 2 for pid in ['V03', 'V04', 'V08', 'V12', 'V14', 'V15', 'V17']})

    def test_evidence_and_selected_washing_reading(self):
        self.assertEqual(len(self.evidence), len(self.records))
        self.assertEqual(sum(len(e['analyses']) for e in self.evidence), 166)
        washing = 0
        for record, proof in zip(self.records, self.evidence):
            sample = record['sample']
            self.assertEqual(proof['sample_sha256'], supplement.record_sha256(sample))
            self.assertEqual(proof['sample_id'], sample['sample_id'])
            self.assertEqual(len(sample['morphological_analyses']), len(proof['analyses']))
            if sample['target'] == 'yıkamadım':
                washing += 1
                readings = {a['dictionary_id'] for a in proof['analyses']}
                self.assertEqual(readings, {'yıkamak_Verb', 'yıkmak_Verb'})
                selected = proof['analyses'][sample['selected_analysis_index']]
                self.assertEqual([m['id'] for m in selected['morphemes']], ['Verb', 'Neg', 'Past', 'A1sg'])
        self.assertEqual(washing, 2)

    def test_replay_explicit_batch_and_verify_all_output_hashes(self):
        rows = supplement.comparison_manifest(self.records)
        manifest, review = supplement.apply_decision(self.plan, self.records, self.evidence, rows, self.decision)
        self.assertEqual(manifest, self.pairs)
        self.assertEqual(review, self.review)
        self.assertEqual(Counter(e['reviewer'] for e in review['samples']), {'Hilal Ay': 140})
        self.assertTrue(all(row['human_review_status'] == 'approved' for row in manifest))
        release = supplement.OUTPUT
        hashes = json.loads((release / 'sha256.json').read_bytes())
        self.assertEqual(set(hashes), {p.name for p in release.iterdir()} - {'sha256.json'})
        for name, digest in hashes.items():
            self.assertEqual(supplement.core.sha256(release / name), digest)

    def test_changed_reviewed_content_blocks_replay(self):
        for field in ('context', 'target', 'selection', 'alternative', 'membership', 'token'):
            with self.subTest(field=field):
                records = copy.deepcopy(self.records)
                evidence = copy.deepcopy(self.evidence)
                rows = supplement.comparison_manifest(records)
                if field == 'context':
                    records[0]['design']['continuation_for_review'] = 'baktım.'
                elif field == 'target':
                    records[0]['sample']['target'] = 'başka'
                elif field == 'selection':
                    records[0]['sample']['selected_analysis_index'] = 1
                elif field == 'alternative':
                    next(e for e in evidence if len(e['analyses']) > 1)['analyses'].pop()
                elif field == 'membership':
                    rows[0]['lower_sample_id'] = rows[1]['lower_sample_id']
                else:
                    records[0]['tokenization']['target_token_ids'][0] += 1
                with self.assertRaisesRegex(ValueError, 'Reviewed inputs changed'):
                    supplement.apply_decision(self.plan, records, evidence, rows, self.decision)

    def test_invalid_batch_or_date_cannot_approve(self):
        rows = supplement.comparison_manifest(self.records)
        for change in (dict(status='pending'), dict(reviewed_at='2026-12-20'),
                       dict(matched_pair_ids=['N01']), dict(reviewer='')):
            with self.subTest(change=change), self.assertRaises(ValueError):
                supplement.apply_decision(self.plan, self.records, self.evidence, rows, dict(self.decision, **change))

    def test_reuse_missing_context_and_wrong_transition_are_rejected(self):
        plan = copy.deepcopy(self.plan)
        plan['pairs'][1]['lower']['lemma'] = plan['pairs'][0]['higher']['lemma']
        with self.assertRaisesRegex(ValueError, 'reused'):
            supplement.plan_seeds(plan)
        plan = copy.deepcopy(self.plan)
        plan['pairs'][0]['prefixes'].pop()
        with self.assertRaisesRegex(ValueError, 'contexts'):
            supplement.plan_seeds(plan)
        for path, key, value in [('sample', 'affix_count', 1), ('design', 'word_char_length', 8),
                                 ('tokenization', 'token_count', 1), ('tokenization', 'prefix_token_ids', [1])]:
            records = copy.deepcopy(self.records)
            records[0][path][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                supplement.comparison_manifest(records)

    def test_builder_refuses_existing_release(self):
        with self.assertRaisesRegex(ValueError, 'new repository directory'):
            supplement.run(supplement.OUTPUT, check=False)
