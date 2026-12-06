"""Explicit local acquisition, strict data and byte-bound output boundaries."""
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from agent_skills_exchange import bounded_evidence as reducer, evidence_batch as batch
from agent_skills_exchange.evidence_limits import EvidenceLimits


def limits(**changes):
    value = dict(metadata_bytes=65536, source_bytes=8*1024*1024, batch_bytes=32*1024*1024,
                 max_sources=16, max_fields=32, output_bytes=4096)
    value.update(changes)
    return EvidenceLimits(**value)


class EvidenceBoundaries(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / 'source.json'
        self.source.write_text('{"zero":0,"unknown":null,"other":1}')
        self.plan = self.root / 'plan.json'
        self.plan.write_text(json.dumps({'sources': [{'name': 'data', 'path': 'source.json',
                                                     'fields': ['zero', 'unknown', 'absent']}]}))

    def single(self, raw, *options, bound=4096, source_bytes=1024, source='-'):
        return subprocess.run([sys.executable, '-B', '-m', 'agent_skills_exchange.bounded_evidence',
            source, '--source-bytes', str(source_bytes), '--output-bytes', str(bound), *options],
            input=raw, capture_output=True, timeout=10)

    def test_explicit_limits_reject_booleans_nonpositive_and_missing_fields(self):
        with self.assertRaises(TypeError):
            EvidenceLimits()
        for field in limits().__dict__:
            for value in (True, 0, -1, 1.5, '4096'):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    limits(**{field: value}).validate()

    def test_receipt_binds_limits_as_well_as_plan_and_sources(self):
        first = batch.build(self.plan, limits=limits())
        second = batch.build(self.plan, limits=limits(output_bytes=2048))
        self.assertEqual(first['evidence'], second['evidence'])
        self.assertNotEqual(first, second)
        self.assertEqual(first['limits'], limits().__dict__)
        selected = json.loads(first['evidence'])['data']
        self.assertEqual(selected['zero'], 0)
        self.assertIsNone(selected['unknown'])
        self.assertEqual(selected['absent']['availability'], 'missing')

    def test_each_acquisition_and_selection_bound_is_enforced(self):
        for selected in (limits(metadata_bytes=1), limits(source_bytes=1), limits(batch_bytes=1),
                         limits(max_fields=1), limits(output_bytes=80)):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                batch.build(self.plan, limits=selected)
        plan = json.loads(self.plan.read_text())
        plan['sources'].append(dict(plan['sources'][0], name='second'))
        self.plan.write_text(json.dumps(plan))
        with self.assertRaises(ValueError):
            batch.build(self.plan, limits=limits(max_sources=1))

    def test_source_file_and_stdin_acquisition_fail_nonzero_without_truncation(self):
        for source in ('-', str(self.source)):
            result = self.single(self.source.read_bytes(), '--fields', 'zero', source_bytes=4, source=source)
            self.assertEqual(result.returncode, 2)
            self.assertLessEqual(len(result.stdout), 4096)
            self.assertEqual(json.loads(result.stdout)['availability'], 'not_returned')

    def test_overspecified_text_range_is_not_a_valid_selection(self):
        result = self.single(b'one\ntwo', '--lines', '1', '3')
        self.assertEqual(result.returncode, 2)
        self.assertIn('line count', json.loads(result.stdout)['reason'])

    def test_malformed_utf8_returns_bounded_failure(self):
        result = self.single(b'\xff', '--fields', 'zero')
        self.assertEqual(result.returncode, 2)
        self.assertLessEqual(len(result.stdout), 4096)
        self.assertEqual(json.loads(result.stdout)['availability'], 'not_returned')

    def test_duplicate_nonfinite_and_overflow_json_fail_at_both_layers(self):
        for raw in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}', '{"x":1e9999}', '{"x":-1e9999}'):
            with self.subTest(raw=raw):
                for embedded in (False, True):
                    value = json.dumps({'text': raw}) if embedded else raw
                    with self.assertRaises(ValueError):
                        reducer.json_document(value, 'text' if embedded else None)

    def test_render_bound_includes_newline_and_does_not_emit_invalid_notice(self):
        for bound in (100, 256, 4096):
            value = reducer.render({'text': 'é' * 3000}, self.source, bound)
            self.assertLessEqual(len((value + '\n').encode()), bound)
            self.assertEqual(json.loads(value)['availability'], 'not_returned')
        with self.assertRaises(ValueError):
            reducer.render({'text': 'oversize'}, self.source, 1)
        tiny = self.single(b'{"zero":0}', '--fields', 'zero', bound=1)
        self.assertEqual(tiny.returncode, 2)
        self.assertEqual(tiny.stdout, b'')

    def test_mail_plain_reply_omits_quote_history(self):
        raw = b'Subject: Example\nFrom: sender@example.invalid\nContent-Type: text/plain; charset=utf-8\n\nCurrent reply.\n\nOn Monday someone wrote:\n> old secret\n'
        result = self.single(raw, '--mail')
        self.assertEqual(result.returncode, 0)
        value = json.loads(result.stdout)
        self.assertEqual(value['reply'], 'Current reply.')
        self.assertNotIn('old secret', result.stdout.decode())

    def test_invalid_plan_shapes_and_deadline_types_fail(self):
        for value in ([], {'sources': [None]}, {'sources': []}, {'sources': {}, 'valid_until_utc': 1},
                      {'sources': [], 'valid_until_utc': False}):
            self.plan.write_text(json.dumps(value))
            with self.subTest(value=value), self.assertRaises((ValueError, KeyError)):
                batch.build(self.plan, limits=limits())

    def test_receipt_cannot_replace_plan_or_symlink(self):
        receipt = self.root / 'receipt.json'
        receipt.symlink_to(self.source)
        original = self.source.read_bytes(), self.plan.read_bytes()
        for target in (receipt, self.plan):
            result = subprocess.run([sys.executable, '-B', '-m', 'agent_skills_exchange.evidence_batch',
                str(self.plan), '--limits-json', json.dumps(limits().__dict__), '--receipt', str(target)],
                capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
        self.assertEqual((self.source.read_bytes(), self.plan.read_bytes()), original)

    def test_receipt_must_fit_its_own_selected_reuse_bound(self):
        receipt = self.root / 'receipt.json'
        selected = limits(metadata_bytes=len(self.plan.read_bytes()) + 1)
        result = subprocess.run([sys.executable, '-B', '-m', 'agent_skills_exchange.evidence_batch',
            str(self.plan), '--limits-json', json.dumps(selected.__dict__), '--receipt', str(receipt)],
            capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertIn('metadata bound', json.loads(result.stdout)['reason'])
        self.assertFalse(receipt.exists())
