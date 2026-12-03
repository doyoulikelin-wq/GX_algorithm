from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from topk import ELEMENTS, PLACEMENTS, STEM_ELEMENTS, rank_actions, rank_directions


def probes(primary=None, secondary=None):
    """Synthetic post-action readings relative to nonzero baselines 4 and 7."""
    rows = []
    for stem, element in STEM_ELEMENTS.items():
        for placement in PLACEMENTS:
            p = (primary or {}).get((stem, placement), (primary or {}).get(element, 0))
            s = (secondary or {}).get((stem, placement), (secondary or {}).get(element, 0))
            rows.append(dict(stem=stem, placement=placement, primary=str(4 + Fraction(p)),
                             secondary=str(7 + Fraction(s))))
    return rows


class TopKTests(unittest.TestCase):
    def test_exact_single_action_and_kth_seat_ties(self):
        almost_two = 2 - Fraction(1, 10**70)
        sample = probes({('甲', 'visible'): 2, ('乙', 'hidden'): almost_two,
                         ('丙', 'visible'): almost_two, ('丁', 'visible'): almost_two},
                        {('乙', 'hidden'): 7, ('丙', 'visible'): 7, ('丁', 'visible'): 1})
        result = rank_actions(4, 7, reversed(sample), k=2)
        self.assertEqual(result['candidate_count'], 20)
        self.assertEqual([(r['rank'], r['stem'], r['delta_primary']) for r in result['rows']],
                         [(1, '甲', '2'), (2, '乙', str(almost_two)), (2, '丙', str(almost_two))])
        self.assertEqual(rank_actions(4, 7, sample, k=2), result)

    def test_direction_normalization_exact_tie_and_representatives(self):
        sample = probes({'木': 1, '火': 1, '土': -1, '金': 1}, {('甲', 'visible'): -1})
        ranked = rank_directions('4', '7', sample, k=32)
        rows = {tuple(r['elements']): r for r in ranked['rows']}
        self.assertEqual(ranked['candidate_count'], len(rows))
        self.assertEqual(len(rows), 32)
        self.assertEqual(ranked['rows'][0]['elements'], ['木', '火', '金'])
        self.assertEqual(rows[('木', '火', '土', '金')]['rank'], rows[('木',)]['rank'])
        self.assertEqual(rows[('木', '火', '土', '金')]['divisor_squared'], 4)
        self.assertEqual(rows[('木', '火', '土', '金')]['primary_sum'], '2')
        wood = rows[('木',)]['representatives']['木']
        self.assertEqual(wood, [dict(stem='甲', placement='hidden'), dict(stem='乙', placement='visible'),
                                dict(stem='乙', placement='hidden')])

    def test_negative_directions_empty_baseline_and_secondary_comparison(self):
        sample = probes({e: -1 for e in ELEMENTS}, {'木': -5, '金': -1, '水': -2, '土': -3, '火': -4})
        rows = rank_directions(4, 7, sample, k=3)['rows']
        self.assertEqual([r['elements'] for r in rows], [[], ['金'], ['水']])
        self.assertEqual((rows[0]['primary_sum'], rows[0]['secondary_sum'], rows[0]['divisor_squared']),
                         ('0', '0', 1))
        self.assertEqual((rows[1]['primary_sum'], rows[1]['secondary_sum']), ('-1', '-1'))
        # Primary directions all tie; the secondary gain uses the same divisor.
        rows = rank_directions(4, 7, probes(secondary={'木': 1, '火': 1}), k=1)['rows']
        self.assertEqual([r['elements'] for r in rows], [['木', '火']])

    def test_all_ties_empty_values_and_large_k(self):
        sample = probes()
        for function, count in [(rank_actions, 20), (rank_directions, 32)]:
            default = function(4, 7, sample)
            self.assertEqual(function(4, 7, sample, None), default)
            self.assertEqual(default['k'], 3)
            self.assertEqual([row['rank'] for row in default['rows']], [1] * count)
            self.assertEqual(len(function(4, 7, sample, k=999)['rows']), count)
            for k in [0, -1, True, '3', 1.5]:
                with self.subTest(function=function.__name__, k=k), self.assertRaises(ValueError):
                    function(4, 7, sample, k)
            for bad in [None, [], sample[:19], sample + [sample[-1]], sample[:19] + [sample[0]],
                        [{'stem': '丙', 'placement': 'other', 'primary': 0, 'secondary': 0}]]:
                with self.subTest(function=function.__name__), self.assertRaises(ValueError):
                    function(4, 7, bad)
        for value in [None, False, 'NaN', '1/0', 0.2]:
            modified = deepcopy(sample)
            modified[0]['primary'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                rank_actions(4, 7, modified)
            with self.subTest(value=value), self.assertRaises(ValueError):
                rank_actions(value, 7, sample)

    def test_threshold_fields_play_no_role(self):
        sample = probes({'火': '0.2', '木': '1/7'})
        changed = [dict(row, primary_climate_floor=999, threshold=-1, loss=0) for row in sample]
        for function in (rank_actions, rank_directions):
            self.assertEqual(function(4, 7, sample), function(4, 7, changed))


if __name__ == '__main__':
    unittest.main()
