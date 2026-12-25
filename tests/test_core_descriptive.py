"""Read-only regression checks for the F2 descriptive analysis."""
import unittest

from scripts import describe_core_run as f2


class CoreDescriptiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records, cls.groups, cls.rows, _, _ = f2.load_verified()

    def test_join_by_id_and_malformed_rows(self):
        joined = f2.join_samples(self.records, self.rows[::-1])
        for row in self.rows:
            self.assertEqual(joined[row['sample_id']]['word_nll'], row['model_result']['word_nll'])
        for rows in (self.rows[:-1], self.rows[:-1] + [self.rows[0]],
                     [dict(self.rows[0], controlled_record_sha256='0' * 64)] + self.rows[1:]):
            with self.assertRaises(ValueError):
                f2.join_samples(self.records, rows)

    def test_directed_contrasts_and_family_units(self):
        joined = f2.join_samples(self.records, self.rows)
        pairs = f2.contrasts(self.records, self.groups, joined)
        expected = {c['contrast_id']: (c['lower_affix_sample_id'], c['higher_affix_sample_id'])
                    for g in self.groups for c in g['contrasts']}
        self.assertEqual(len(pairs), 180)
        self.assertEqual({p['contrast_id']: (p['lower_sample_id'], p['higher_sample_id']) for p in pairs},
                         expected)
        units = f2.family_means(pairs)
        self.assertEqual(len(units), 90)
        field = 'delta_mean_subsequent_token_entropy'
        self.assertEqual(sum(p[field] is not None for p in pairs), 52)
        self.assertEqual(sum(u[field] is not None for u in units), 26)
        for unit in units:
            a, b = (expected[c] for c in unit['contrast_ids'])
            differences = [joined[y]['word_nll'] - joined[x]['word_nll'] for x, y in (a, b)]
            self.assertEqual(unit['delta_word_nll'], sum(differences) / 2)
        with self.assertRaises(ValueError):
            f2.family_means(pairs[:-1])

    def test_sample_sd_and_undefined_values(self):
        data = f2.describe([1, None, 3, 5])
        self.assertEqual((data['n'], data['undefined'], data['sd'], data['q1'], data['q3']), (3, 1, 2, 2, 4))
        self.assertIsNone(f2.describe([None])['mean'])
        self.assertIsNone(f2.describe([0])['sd'])
        self.assertIsNone(f2.difference(None, 1))
