"""Acceptance oracles from tables 6.1, 7.1, 8.1 and 9 of GX-120-TOPK-V2."""
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import bazi_universal_120_v2 as core


STEMS = '甲乙丙丁戊己庚辛壬癸'
MONTHS = '寅卯辰巳午未申酉戌亥子丑'
ELEMENTS = '木火土金水'
TZ8 = timezone(timedelta(hours=8))
MICROSECOND = timedelta(microseconds=1)
YEARS_10 = timedelta(seconds=31556952 * 10)

# Independently transcribed by day stem, in solar-month order beginning at 立春.
GODS = (
    '丙癸 庚丁 庚丁 癸庚 癸庚 癸庚 丁庚 丁庚 癸丁 庚丁 丁庚 丁庚',
    '丙癸 丙癸 丙癸 癸辛 癸辛 癸甲 丙癸 丙癸 癸甲 丙戊 丙戊 丙甲',
    '壬庚 壬庚 壬甲 壬庚 壬庚 壬庚 壬甲 壬甲 甲壬 甲戊 甲戊 甲壬',
    '庚甲 庚甲 甲庚 甲庚 壬甲 甲壬 甲庚 甲庚 甲庚 甲庚 甲庚 甲庚',
    '丙癸 丙癸 甲丙 甲癸 壬甲 癸甲 丙甲 丙癸 甲癸 丙甲 丙甲 丙甲',
    '丙庚 丙癸 丙甲 癸辛 癸辛 癸辛 丙癸 丙癸 甲癸 丙甲 丙戊 丙甲',
    '丙甲 丁甲 甲丁 壬戊 壬庚 壬甲 丁甲 丁甲 甲壬 丁丙 丁甲 丙甲',
    '己壬 壬甲 壬甲 壬庚 壬己 壬庚 壬甲 壬甲 壬甲 丙壬 丙壬 丙壬',
    '庚丙 庚戊 甲庚 壬辛 庚癸 辛甲 戊丁 甲庚 甲丙 戊丙 戊丙 丙甲',
    '辛丙 庚辛 丙辛 辛壬 庚壬 庚辛 丁甲 辛丙 辛甲 丙庚 丙辛 丙辛',
)

# Integer score ticks of 10^-5 avoid float roundoff even in the test oracle.
GOLDEN = (
    ('己卯 丙子 戊午 戊午',
     '明甲 明丙 支寅 藏甲 藏丙', [17287, 14341, 13658, 12162, 7631], '木火 木 火', [28182, 14787, 11841]),
    ('己卯 丙子 戊午 戊午 甲戌 丙午 己亥 庚戌 甲申',
     '支寅 明丙 藏丙 明甲 藏甲', [24529, 12594, 6573, 5458, 3717], '木火 火 木', [13265, 10094, 2958]),
    ('戊辰 甲子 戊子 癸丑',
     '明丙 藏丙 支寅 支巳 明甲', [25400, 14214, 11033, 9003, 7244], '木火土 木火 火土', [28749, 28152, 24067]),
    ('己巳 丙子 戊午 戊午 庚辰 丙午 甲午 丙午 丙申',
     '明壬 明辛 藏壬 藏癸 支申', [16513, 8728, 7798, 6655, 5763], '木金水 金水 水', [20493, 17935, 14013]),
    ('癸亥 乙卯 乙未 壬午',
     '明丙 藏丙 支巳 明丁 藏丁', [29710, 17867, 17460, 16798, 9625], '火金 火土 火', [27451, 27295, 27210]),
    ('丙午 甲午 庚午 壬午',
     '明壬 藏壬 支申 明庚 明己', [16410, 9030, 8862, 7203, 6067], '土金水 金水 土水', [20692, 18628, 17537]),
    ('庚申 甲申 甲申 庚午',
     '明丁 明丙 藏丁 支午 藏丙', [12485, 8173, 7160, 4340, 4148], '木火 火 木', [11122, 9985, 808]),
    ('戊戌 辛酉 辛酉 戊戌',
     '明壬 支亥 藏壬 明癸 支子', [31611, 22614, 20202, 15735, 12968], '木火水 木水 火水', [37808, 36875, 30368]),
)

# Table 7.1 in rank order: action ID, ΔJ, ΔH_primary, ΔH_secondary, ΔTheta (10^-6).
ACTION_TABLE = '''
22 245294 708426 192987 855502
4 125942 401602 -22779 402517
5 65728 201972 -11730 202404
0 54582 18919 768623 194331
1 37169 16113 492034 128021
6 36630 -11540 -22748 195185
25 28708 53692 -71102 116334
27 20563 7597 99763 86310
7 18408 -6066 -11711 97974
2 17309 23783 -17873 72264
23 14607 32933 23023 49421
3 6292 13475 -15452 23377
26 4725 -3355 -5319 26970
9 -2950 -7082 -8893 -6965
11 -3078 -7095 -8782 -7608
8 -5850 -13690 -17428 -13338
30 -6564 -7487 -15389 -25618
24 -6998 22502 50228 -54392
29 -12105 19262 -2039 -68942
31 -20781 290 247412 -129479
15 -23443 -5120 -19301 -111476
13 -24283 -5267 -23646 -115072
10 -26812 -26659 -234335 -75686
21 -33004 -10622 -21968 -154532
20 -34652 -6587 25697 -171647
28 -45142 -11133 -20208 -215601
12 -47687 -10203 -44719 -223929
19 -56610 -10535 39900 -279465
17 -68719 -12917 47323 -339068
18 -89651 -11344 66868 -443079
14 -98760 -180075 -20709 -347205
16 -137239 -24235 82415 -673111
'''

# Table 8.1 publishes these 16 seats (including empty and last).
DIRECTION_TABLE = '''
1 木火 132652 182652
2 火 100942 125942
3 木 29582 54582
4 木火土 103929 178929
5 木火金 83970 158970
6 火土 71986 121986
7 木火土金 55548 155548
8 火金 52944 102944
9 木火水 52029 127029
10 木火土水 24343 124343
11 火土金 24341 99341
12 火水 19066 69066
13 木火金水 2569 102569
14 木土 1825 51825
15 空 0 0
32 土金水 -157387 -82387
'''


class UniversalRulesTest(unittest.TestCase):
    def test_public_source_locations_cover_the_same_120_cells_without_private_quotes(self):
        root = Path(__file__).resolve().parents[1]
        atlas = json.loads((root / 'rules/universal_source_locations.json').read_text(encoding='utf-8'))
        expected = {stem + month: pair for stem, row in zip(STEMS, GODS)
                    for month, pair in zip(MONTHS, row.split())}
        self.assertEqual({cell: row['pair'] for cell, row in atlas['cells'].items()}, expected)
        sources = atlas['sources']
        all_locations = [record for row in atlas['cells'].values() for record in [row, *row.get('other_passages', [])]]
        self.assertEqual(set(sources), {r['source'] for r in all_locations})
        for source in sources.values():
            self.assertEqual(Path(source['file']).name, source['file'])
            self.assertRegex(source['sha256'], r'^[0-9a-f]{64}$')
            self.assertTrue(source['source_url'].startswith('https://'))
        roles = {'explicit_pair', 'chapter_context', 'conditional_or_variant', 'different_order', 'different_pair'}
        for row in all_locations:
            with self.subTest(passage=row['passage_id']):
                self.assertIn(row['relationship'], roles)
                self.assertGreater(row['source_line'], 0)
                self.assertGreater(row['file_line'], 0)
                self.assertGreaterEqual(row['quote_start'], 0)
                self.assertGreater(row['quote_end'], row['quote_start'])
                self.assertRegex(row['quote_sha256'], r'^[0-9a-f]{64}$')
                self.assertTrue(row['passage_id'].startswith(row['source'] + '-'))
                self.assertTrue(row['section'])
                self.assertNotIn('quote', row)
        self.assertEqual(atlas['cells']['戊子']['relationship'], 'explicit_pair')
        self.assertEqual(atlas['cells']['戊亥']['relationship'], 'different_order')
        # The first clause of one paragraph can match the engineering table while
        # its continuation changes or contradicts which stems take priority.
        for cell in ('辛寅', '壬未', '戊戌'):
            self.assertNotEqual(atlas['cells'][cell]['relationship'], 'explicit_pair')

    def test_all_120_cells_have_the_specified_gods_and_two_complete_rankings(self):
        branch_order = '子丑寅卯辰巳午未申酉戌亥'
        ids = set()
        for day_idx, row in enumerate(GODS):
            for month_idx, gods in enumerate(row.split()):
                month = MONTHS[month_idx]
                # 甲子 year begins with 丙寅; day numbers 0..9 are legal sexagenary pairs.
                pillars = ['甲子', STEMS[(2 + month_idx) % 10] + month,
                           STEMS[day_idx] + branch_order[day_idx], STEMS[2 * day_idx % 10] + '子']
                with self.subTest(day=STEMS[day_idx], month=month):
                    result = core.rank_all_32(pillars, k=32)
                    rule_id = f'GX-120-TOPK-V2::{STEMS[day_idx]}-{month}'
                    self.assertEqual(result['rule_id'], rule_id)
                    ids.add(rule_id)
                    base = result['baseline']
                    self.assertEqual(base['primary_god'] + base['secondary_god'], gods)
                    self.assertIsInstance(base['J'], Fraction)
                    weights = ((9, 3, 4, 2, 2) if month in '亥子丑巳午未' else
                               (7, 3, 3, 5, 2) if month in '寅申戌' else (5, 3, 1, 9, 2))
                    self.assertEqual(tuple(20 * w for w in base['regime_weights']), weights)
                    self.assertEqual(base['J'], sum(w * u for w, u in zip(base['regime_weights'], base['utilities'])))
                    self.assertEqual({r['id'] for r in result['actions']}, set(range(32)))
                    self.assertEqual({tuple(r['elements']) for r in result['directions']}, {
                        group for n in range(6) for group in combinations(ELEMENTS, n)})
        self.assertEqual(len(ids), 120)

    def test_eight_golden_charts(self):
        for number, (pillars, names, deltas, tags, scores) in enumerate(GOLDEN, 1):
            with self.subTest(golden=number):
                result = core.rank_all_32(pillars.split(), k=5)
                actions = result['actions']
                dirs = result['directions'][:3]
                self.assertEqual([r['rank'] for r in actions], list(range(1, 6)))
                self.assertEqual([r['name'] for r in actions], names.split())
                self.assertEqual([round(r['delta_J'] * 100000) for r in actions], deltas)
                self.assertEqual([r['tag'] for r in dirs], tags.split())
                self.assertEqual([round(r['V'] * 100000) for r in dirs], scores)

    def test_full_published_g2_scores_and_all_joint_recomputations(self):
        pillars = GOLDEN[1][0].split()
        result = core.rank_all_32(pillars, k=32)
        base = result['baseline']
        self.assertEqual(round(base['J'] * 1000000), 218959)
        observed = []
        score_fields = ('delta_J', 'delta_primary', 'delta_secondary', 'delta_theta')
        for seat, row in enumerate(result['actions'], 1):
            self.assertEqual(row['rank'], seat)
            self.assertTrue(all(isinstance(value, Fraction) for value in row['key']))
            observed.append([row['id'], *(round(row[field] * 1000000) for field in score_fields)])
        self.assertEqual(observed, [list(map(int, row.split())) for row in ACTION_TABLE.strip().splitlines()])
        for line in DIRECTION_TABLE.strip().splitlines():
            rank, tag, v, dj = line.split()
            row = result['directions'][int(rank) - 1]
            self.assertEqual((row['rank'], row['tag'], round(row['V'] * 1000000),
                              round(row['raw_delta_J'] * 1000000)), (int(rank), tag, int(v), int(dj)))

        best = {e: max((r for r in result['actions'] if r['id'] < 20 and r['element'] == e),
                       key=lambda r: r['key']) for e in ELEMENTS}
        by_group = {tuple(r['elements']): r for r in result['directions']}
        for group, row in by_group.items():
            with self.subTest(group=group):
                probe_ids = [best[e]['id'] for e in group]
                expected_gain = core.evaluate_state(pillars, probe_ids)['J'] - base['J']
                self.assertIsInstance(row['V'], Fraction)
                self.assertEqual(row['raw_delta_J'], expected_gain)
                self.assertEqual(row['V'], expected_gain - Fraction(len(group), 40))
                if group:
                    subsets = [s for n in range(len(group)) for s in combinations(group, n)]
                    pure = all(best[e]['delta_J'] > 0 for e in group) and all(row['V'] > by_group[s]['V'] for s in subsets)
                    self.assertEqual(row['pure'], pure)
                    self.assertEqual(row['key'][0], int(pure))
                    self.assertEqual(row['representatives'], {e: [best[e]['name']] for e in group})
                else:
                    self.assertEqual((row['key'][0], row['V'], row['raw_delta_J']), (0, 0, 0))
        self.assertNotEqual(by_group[('木', '火')]['raw_delta_J'], best['木']['delta_J'] + best['火']['delta_J'])
        for scope, indices in (('stems_20', set(range(20))), ('branches_12', set(range(20, 32)))):
            scoped = core.rank_all_32(pillars, action_scope=scope, k=32)
            self.assertEqual([r['id'] for r in scoped['actions']], [r['id'] for r in result['actions'] if r['id'] in indices])
            self.assertEqual(scoped['directions'], result['directions'])

    def test_competition_ranks_keep_ties_with_exact_keys_and_empty_can_win(self):
        pillars = GOLDEN[0][0].split()
        base = core.evaluate_state(pillars)
        # All scores are negative. Two first-place actions differ from third by 10^-80.
        def controlled_state(pillars, probes=()):
            if not probes:
                return base
            gain = sum(-1 if i in (0, 1) else -1 - Fraction(1, 10**80) for i in probes)
            return dict(base, J=base['J'] + gain)

        with patch.object(core, '_evaluate_normalized', controlled_state):
            result = core.rank_all_32(pillars, k=1)
        self.assertEqual([(r['id'], r['rank']) for r in result['actions']], [(0, 1), (1, 1)])
        self.assertEqual([(r['tag'], r['rank']) for r in result['directions']], [('空', 1)])

    def test_tensor_roundtrip_and_guard_against_wrong_calendar_encodings(self):
        active = GOLDEN[1][0].split()
        for stage, pillars in enumerate((active[:4], [*active[:4], None, *active[5:]], active)):
            vec = core.encode_vector_210(pillars)
            self.assertEqual(len(vec), 210)
            self.assertEqual(vec[:3], [int(i == stage) for i in range(3)])
            stage_read, slots, presence, vis, branches, hidden = core.decode_and_project_x(vec)
            self.assertEqual(stage_read, stage)
            self.assertEqual(slots, list(pillars) + [None] * (9 - len(pillars)))
            self.assertEqual([sum(r) for r in hidden], presence)
            self.assertEqual([sum(r) for r in vis], presence)
            self.assertEqual([sum(r) for r in branches], presence)
            # 午 hides 丁 and 己 in 7:5, not its surface stem 戊.
            self.assertEqual((hidden[2][3], hidden[2][5]), (Fraction(7, 12), Fraction(5, 12)))
            corrupt = vec.copy()
            corrupt[:3] = [int(i == (stage + 1) % 3) for i in range(3)]
            with self.assertRaises(ValueError):
                core.decode_and_project_x(corrupt)
        bad_slot = [*active[:5], None, *active[6:]]
        for pillars in (active[:5], bad_slot, ['甲丑', *active[1:4]], ['丙午', *active[1:4]],
                        [*active[:3], '丙子'], [*active[:5], '甲子', *active[6:]],
                        [*active[:8], '壬子'], [*active[:5], None, None, None, None]):
            with self.subTest(pillars=pillars), self.assertRaises(ValueError):
                core.encode_vector_210(pillars)
        for zi_hour in ('壬子', '甲子'):
            self.assertEqual(core.validate_and_normalize_pillars([*active[:3], zi_hour])[0], 0)
        clean = core.encode_vector_210(active[:4])
        for index in (3, 4, 3 + 23 * 8 + 1):
            damaged = clean.copy()
            damaged[index] ^= 1
            with self.subTest(index=index), self.assertRaises(ValueError):
                core.decode_and_project_x(damaged)
        for k in (True, 0, -1, Fraction(3, 2), '3'):
            with self.subTest(k=k), self.assertRaises(ValueError):
                core.rank_all_32(active, k=k)
        with self.assertRaises(ValueError):
            core.rank_all_32(active, action_scope='unknown')
        for probes in ((0, 0), (-1,), (32,), (True,), ('4',)):
            with self.subTest(probes=probes), self.assertRaises(ValueError):
                core.evaluate_state(active, probes)


class CivilCalendarTest(unittest.TestCase):
    def test_known_terms_and_shanghai_chart(self):
        for deg, known, tolerance in (
            (255, datetime(1999, 12, 7, 21, 47, 36, tzinfo=TZ8), 40),
            (315, datetime(2024, 2, 4, 16, 27, 5, tzinfo=TZ8), 45),
        ):
            self.assertLess(abs(core.find_jie_utc_timestamp(known.year, deg) - int(known.timestamp())), tolerance)
        birth = datetime(2000, 1, 1, 12, tzinfo=TZ8)
        obs = datetime(2026, 12, 2, 16, 28, 15, tzinfo=TZ8)
        self.assertEqual(core.nine_pillars_from_datetimes(birth, '121.4737', 'male', obs, '121.4737'),
                         GOLDEN[1][0].split())

    def test_all_12_solar_months_are_left_closed_at_the_computed_second(self):
        for month_index, deg in enumerate((315, 345, 15, 45, 75, 105, 135, 165, 195, 225, 255, 285)):
            instant = datetime.fromtimestamp(core.find_jie_utc_timestamp(2024, deg), TZ8)
            before = core.four_pillars_at_instant(instant - MICROSECOND, 120)[0]
            at = core.four_pillars_at_instant(instant, 120)[0]
            with self.subTest(degrees=deg):
                self.assertEqual(before[1][1], MONTHS[month_index - 1])
                self.assertEqual(at[1][1], MONTHS[month_index])
                self.assertEqual(before[0] != at[0], month_index == 0)

    def test_continuous_start_and_decadal_steps_in_both_directions(self):
        lichun = datetime.fromtimestamp(core.find_jie_utc_timestamp(2000, 315), TZ8)
        for gender, first, second, thirteenth in (
            ('male', '己卯', '庚辰', '辛卯'), ('female', '丁丑', '丙子', '乙丑')
        ):
            for offset, expected in (
                (timedelta(), first), (YEARS_10 - MICROSECOND, first), (YEARS_10, second),
                (YEARS_10 * 12, thirteenth), (YEARS_10 * 14, thirteenth),
            ):
                with self.subTest(gender=gender, offset=offset):
                    got = core.nine_pillars_from_datetimes(lichun, '120', gender, lichun + offset)
                    self.assertEqual(got[4], expected)
        birth = lichun + timedelta(seconds=1)
        # 阳年女逆行: 1 s of natal-to-jie distance gives exactly 121.7475 s to activation.
        activation = birth + timedelta(microseconds=121747500)
        for when, expected in ((activation - MICROSECOND, None), (activation, '丁丑')):
            got = core.nine_pillars_from_datetimes(birth, 120, 'female', when)
            self.assertEqual(got[4], expected)
        with self.assertRaises(ValueError):
            core.nine_pillars_from_datetimes(birth, 120, 'male', birth - MICROSECOND)

    def test_split_zi_and_longitude_select_the_local_day_and_hour(self):
        start = datetime(2000, 1, 1, 23, tzinfo=TZ8)
        for t, zi_mode, expected in (
            (start - MICROSECOND, 'split-zi', ('戊午', '癸亥')),
            (start, 'split-zi', ('戊午', '甲子')),
            (start, 'zi23', ('己未', '甲子')),
            (start + timedelta(hours=1), 'split-zi', ('己未', '甲子')),
        ):
            with self.subTest(when=t, mode=zi_mode):
                self.assertEqual(tuple(core.four_pillars_at_instant(t, 120, zi_mode=zi_mode)[0][2:]), expected)
        west = Fraction(120) - Fraction(1, 240000000)
        self.assertEqual(core.true_solar_time(start, west), start - MICROSECOND)
        self.assertEqual(core.true_solar_time(start, '121.4737'), start + timedelta(seconds=353, microseconds=688000))
        for lon in (True, 121.5, '181', '-181'):
            with self.subTest(lon=lon), self.assertRaises(ValueError):
                core.four_pillars_at_instant(start, lon)
        with self.assertRaises(ValueError):
            core.four_pillars_at_instant(start.replace(tzinfo=None), '120')


if __name__ == '__main__':
    unittest.main()
