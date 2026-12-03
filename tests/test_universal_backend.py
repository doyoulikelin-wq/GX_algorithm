"""Exercise the v2.1 production analysis entry points with a synthetic private release."""
from contextlib import closing
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import pipeline
from universal_backend import display


NEW = 'gx-universal-input-2.1'
OLD = 'core-yongshen-input-0.1'
BIRTH = {'at': '2000-01-01T12:00:00+08:00', 'longitude': '121.4737', 'gender': 'male'}
OBS = {'at': '2026-12-02T16:28:15+08:00', 'longitude': '121.4737'}
NATAL = ['己卯', '丙子', '戊午', '戊午']
FLOW = ['甲戌', '丙午', '己亥', '庚戌', '甲申']
NATAL_OBJECT = dict(zip(('year', 'month', 'day', 'hour'), NATAL))
FLOW_OBJECT = dict(zip(('luck', 'year', 'month', 'day', 'hour'), FLOW))
SOURCE_FILE = 'app/universal_sources.json'


class BackendContractTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.release = Path(temp.name)
        self.database = self.release / 'catalog.sqlite'
        self.metadata = {'seed_sha256': 'c' * 64, 'built_at': '2000-01-01T00:00:00Z'}
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute('CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
            db.executemany('INSERT INTO meta VALUES (?, ?)', [(k, json.dumps(v)) for k, v in self.metadata.items()])
        self.citation = {
            'passage_id': 'synthetic-wu-zi', 'title': '示例测试书', 'section': '示例章节',
            'quote': '仅用于响应契约测试。', 'claim_role': 'method_basis',
            'attached_to_confirmed_result': True, 'source_kind': 'classical_primary_body',
        }
        cells = {
            '戊子': {'classical_citations': [self.citation]},
            '辛酉': {'classical_citations': [], 'source_context': [{'passage_id': 'synthetic-context-only'}]},
        }
        packet = self.release / SOURCE_FILE
        packet.parent.mkdir()
        packet.write_text(json.dumps({'cells': cells}, ensure_ascii=False), encoding='utf-8')
        self.lock = {
            'files': {SOURCE_FILE: hashlib.sha256(packet.read_bytes()).hexdigest()},
            'seed_sha256': self.metadata['seed_sha256'],
            'catalog_sha256': hashlib.sha256(self.database.read_bytes()).hexdigest(),
        }
        (self.release / 'release-lock.json').write_text(json.dumps(self.lock), encoding='utf-8')

    def analyze(self, request):
        return pipeline.analyze(request, self.release, self.database, self.lock, self.metadata)

    def cli(self, raw):
        process = subprocess.run(
            [sys.executable, '-B', str(ROOT / 'src/pipeline.py'), '--release', str(self.release),
             '--db', str(self.database), 'analyze', '-'], input=raw, text=True, capture_output=True, check=False)
        return process.returncode, json.loads(process.stdout)

    def test_both_wire_formats_and_civil_input_give_the_same_current_answer(self):
        direct = self.analyze({'schema': NEW, 'pillars': NATAL + FLOW})
        civil = self.analyze({'schema': NEW, 'birth': BIRTH, 'observations': [OBS]})
        legacy = self.analyze({
            'schema': OLD, 'input_origin': 'external_pillars', 'pillars': NATAL_OBJECT,
            'locations': {'birth': '上海', 'current': '上海'},
            'samples': [{'at': OBS['at'], 'pillars': FLOW_OBJECT}],
        })
        for result in (direct, civil, legacy):
            self.assertEqual((result['schema'], result['engine_status']), ('bazi-evidence-chain-0.2', 'computed'))
            self.assertEqual(result['native_result']['pillars'], NATAL_OBJECT)
            self.assertEqual(len(result['timeline']), 1)
            self.assertEqual(result['natal']['stage'], 0)
            self.assertEqual(result['natal']['actions'][0]['name'], '明甲')
            current = result['timeline'][0]
            self.assertEqual(current['method'], 'GX-120-TOPK-V2::戊-子')
            self.assertEqual(current['stage'], 2)
            self.assertEqual(current['supplied_time_pillars'], FLOW_OBJECT)
            self.assertEqual(current['actions'][0]['name'], '支寅')
            self.assertEqual(current['status'], 'determined')
            self.assertEqual(current['auxiliary']['alternatives'], [{'elements': ['木', '火']}])
            self.assertTrue(current['reason'])
            self.assertEqual(current['classical_citations'], [self.citation])
            self.assertEqual(current['actions'], direct['timeline'][0]['actions'])
            self.assertEqual(current['directions'], direct['timeline'][0]['directions'])
            self.assertEqual(current['baseline'], direct['timeline'][0]['baseline'])
            self.assertEqual(current['evaluated'], {'actions': 32, 'directions': 32})
            self.assertEqual(len(current['vector_210']), 210)
            self.assertEqual(result['chain_summary']['points_with_verified_method_citations'], 1)
            self.assertEqual(result['provenance']['source_packet_sha256'], self.lock['files'][SOURCE_FILE])
            self.assertTrue(result['chain_summary']['all_returned_conclusions_have_method_citations'])
            json.dumps(result, allow_nan=False)
        self.assertIsNone(direct['timeline'][0]['at'])
        for result in (legacy, civil):
            self.assertEqual(result['timeline'][0]['at'], OBS['at'])

    def test_unstarted_luck_and_duplicate_observation_instants_keep_their_own_rows(self):
        prior = {'at': '2001-01-01T12:00:00+08:00'}
        # Both representations of the later instant use Shanghai's geographic longitude.
        utc_observation = {'at': '2026-12-02T08:28:15Z', 'longitude': OBS['longitude']}
        request = {'schema': NEW, 'birth': BIRTH, 'observations': [prior, OBS, utc_observation], 'k': 1}
        result = self.analyze(request)
        rows = result['timeline']
        self.assertEqual([r['at'] for r in rows], [r['at'] for r in request['observations']])
        self.assertEqual([r['stage'] for r in rows], [1, 2, 2])
        self.assertIsNone(rows[0]['supplied_time_pillars']['luck'])
        self.assertEqual(rows[1]['pillars'], rows[2]['pillars'])
        self.assertEqual(rows[1]['directions'], rows[2]['directions'])
        self.assertEqual(rows[2]['actions'][0]['rank'], 1)
        self.assertEqual(result['chain_summary']['computed_points'], 3)
        supplied = self.analyze({'schema': NEW, 'pillars': rows[0]['pillars'], 'k': 1})
        self.assertEqual(supplied['timeline'][0]['stage'], 1)
        self.assertEqual(rows[0]['actions'], supplied['timeline'][0]['actions'])
        # The same instant at the Greenwich meridian changes the true solar hour.
        moved = self.analyze({'schema': NEW, 'birth': BIRTH, 'observations': [dict(utc_observation, longitude=0)]})
        self.assertEqual(moved['timeline'][0]['pillars'][5:8], FLOW[1:4])
        self.assertNotEqual(moved['timeline'][0]['pillars'][8], FLOW[4])

    def test_citation_attachment_is_exact_to_the_cell_and_context_is_not_a_quote(self):
        for natal, expected_context in (('戊戌 辛酉 辛酉 戊戌', [{'passage_id': 'synthetic-context-only'}]),
                                        ('庚申 甲申 甲申 庚午', [])):
            with self.subTest(natal=natal):
                result = self.analyze({'schema': NEW, 'pillars': natal.split(), 'k': 1})
                self.assertEqual(result['timeline'], [])
                row = result['natal']
                self.assertEqual(row['classical_citations'], [])
                self.assertEqual(row['source_context'], expected_context)
                self.assertNotEqual(row['evidence_status'], 'verified_method_basis_attached')
                self.assertFalse(result['chain_summary']['all_returned_conclusions_have_method_citations'])
                self.assertEqual(row['engineering_basis'][0]['day_stem'], natal.split()[2][0])
                self.assertEqual(row['engineering_basis'][0]['month_branch'], natal.split()[1][1])
                self.assertFalse(result['boundaries']['classical_text_proves_engineering_coefficients'])

    def test_wire_decimals_preserve_exact_half_even_and_guard_digits(self):
        # A quotient may be indistinguishable in binary floating point on either
        # side of a 15th-digit tie. It can also carry into the next power of ten.
        epsilon = Fraction(1, 10**5000)
        values = [Fraction(0), Fraction(120), Fraction(1, 2), Fraction(1, 3), Fraction(1, 40),
                  Fraction(10**2000), Fraction(1, 10**2000), Fraction(2**8000, 3**4999)]
        for tie in ('1.234567890123445', '1.234567890123455', '9.999999999999995'):
            center = Fraction(tie)
            values.extend((center - epsilon, center, center + epsilon))
        values += [-v for v in values]
        with localcontext() as reference:
            reference.prec = 15
            reference.rounding = ROUND_HALF_EVEN
            expected = [str(Decimal(v.numerator) / Decimal(v.denominator)) for v in values]
        self.assertEqual(display({'scores': tuple(values), 'label': '测试'}),
                         {'scores': expected, 'label': '测试'})

    def test_scope_k_and_rational_scores_survive_cli_json_roundtrip(self):
        req = {'schema': NEW, 'pillars': NATAL + FLOW, 'k': 40, 'action_scope': 'branches_12'}
        code, result = self.cli(json.dumps(req))
        self.assertEqual(code, 0)
        row = result['timeline'][0]
        self.assertEqual(len(row['actions']), 12)
        self.assertEqual(len(row['directions']), 32)
        self.assertEqual({a['id'] for a in row['actions']}, set(range(20, 32)))
        self.assertEqual(row['actions'][0]['name'], '支寅')
        self.assertEqual(row['directions'][0]['tag'], '木火')
        for field, published in ((row['baseline']['J'], '0.218959'),
                                 (row['actions'][0]['delta_J'], '0.245294'),
                                 (row['directions'][0]['V'], '0.132652')):
            self.assertIsInstance(field, str)
            self.assertEqual(Decimal(field).quantize(Decimal('0.000001')), Decimal(published))
        self.assertEqual(result['provenance']['ranking_arithmetic'], 'exact_rational')

    def test_invalid_and_ambiguous_payloads_have_no_partial_chart_or_fallback(self):
        for request in (
            {'schema': NEW, 'birth': BIRTH, 'pillars': NATAL},
            {'schema': NEW, 'birth': BIRTH, 'observations': [], 'samples': []},
            {'schema': NEW, 'pillars': NATAL + FLOW, 'samples': []},
            {'schema': NEW, 'pillars': NATAL, 'input_origin': 'civil_datetime'},
            {'schema': NEW, 'birth': BIRTH, 'input_origin': 'external_pillars'},
            {'schema': NEW, 'birth': dict(BIRTH, at='2000-01-01T12:00:00')},
            {'schema': NEW, 'birth': dict(BIRTH, longitude=121.4737)},
            {'schema': NEW, 'birth': dict(BIRTH, longitude='181')},
            {'schema': NEW, 'birth': BIRTH, 'observations': [dict(OBS, at='1999-01-01T00:00:00Z')]},
            {'schema': NEW, 'pillars': NATAL, 'k': True},
            {'schema': NEW, 'pillars': NATAL, 'action_scope': 'stems'},
            {'schema': OLD, 'input_origin': 'external_pillars', 'pillars': NATAL},
            {'schema': OLD, 'input_origin': 'external_pillars', 'pillars': NATAL_OBJECT, 'samples': [None] * 33},
            {'schema': NEW, 'pillars': NATAL, 'samples': [
                {'at': OBS['at'], 'pillars': FLOW_OBJECT},
                {'at': OBS['at'], 'pillars': dict(FLOW_OBJECT, month='甲子')}]},
        ):
            with self.subTest(request=request):
                result = self.analyze(request)
                self.assertEqual(result['status'], 'invalid_input')
                self.assertIsNone(result.get('natal'))
                self.assertFalse(result.get('timeline'))
        code, value = self.cli('{"schema":"gx-universal-input-2.1","pillars":[],"pillars":[]}')
        self.assertEqual((code, value['status']), (2, 'invalid_input'))

    def test_cli_detects_tampered_private_citations_before_ranking(self):
        source = self.release / SOURCE_FILE
        source.write_bytes(source.read_bytes() + b' ')
        code, result = self.cli(json.dumps({'schema': NEW, 'pillars': NATAL}))
        self.assertEqual((code, result['status']), (3, 'integrity_or_runtime_error'))
        self.assertIn('release_integrity_failure', result['reason'])
        self.assertIsNone(result.get('natal'))


if __name__ == '__main__':
    unittest.main()
