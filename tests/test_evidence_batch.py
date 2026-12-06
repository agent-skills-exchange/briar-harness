"""Offline regressions for content-bound reuse, combined caps and freshness."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

MODULE = 'agent_skills_exchange.evidence_batch'


class EvidenceBatchTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.source = self.root / 'source.json'
        self.source.write_text('{"count":0,"cache":null}')
        self.plan = self.root / 'plan.json'
        self.receipt = self.root / 'receipt.json'
        self.write_plan()

    def write_plan(self, **extra):
        value = {'sources': [{'name': 'usage', 'path': 'source.json', 'fields': ['count', 'cache', 'missing']}]}
        value.update(extra)
        self.plan.write_text(json.dumps(value))

    def run_cli(self, *extra):
        result = subprocess.run([sys.executable, '-m', MODULE, str(self.plan), '--limits-json', '{"metadata_bytes": 65536, "source_bytes": 8388608, "batch_bytes": 33554432, "max_sources": 16, "max_fields": 32, "output_bytes": 4096}', *extra], capture_output=True, timeout=10)
        self.assertLessEqual(len(result.stdout), 4096)
        return result.returncode, json.loads(result.stdout)

    def save_receipt(self):
        self.assertEqual(self.run_cli('--receipt', str(self.receipt))[0], 0)

    def test_zero_null_and_missing_remain_distinct(self):
        code, data = self.run_cli()
        self.assertEqual(code, 0)
        self.assertEqual(data['usage']['count'], 0)
        self.assertIsNone(data['usage']['cache'])
        self.assertEqual(data['usage']['missing']['availability'], 'missing')

    def test_reuse_omits_repeated_evidence_and_receipt_is_private(self):
        self.save_receipt()
        code, data = self.run_cli('--receipt', str(self.receipt), '--reuse')
        self.assertEqual(code, 0)
        self.assertEqual(data['availability'], 'unchanged')
        self.assertFalse(data['evidence_repeated'])
        self.assertEqual(self.receipt.stat().st_mode & 0o777, 0o600)

    def test_source_change_invalidates_even_when_selected_values_match(self):
        self.save_receipt()
        self.source.write_text('{"count":0,"cache":null,"new_unselected_field":1}')
        code, data = self.run_cli('--receipt', str(self.receipt), '--reuse')
        self.assertEqual(code, 2)
        self.assertIn('stale', data['reason'])

    def test_modified_receipt_is_rejected(self):
        self.save_receipt()
        data = json.loads(self.receipt.read_text())
        data['evidence'] = '{"usage":{"count":999}}'
        self.receipt.write_text(json.dumps(data))
        self.assertEqual(self.run_cli('--receipt', str(self.receipt), '--reuse')[0], 2)

    def test_expired_or_naive_deadlines_fail_closed(self):
        for deadline in ['2000-01-01T00:00:00Z', '2099-01-01T00:00:00']:
            self.write_plan(valid_until_utc=deadline)
            self.assertEqual(self.run_cli()[0], 2)

    def test_combined_unicode_selections_are_not_silently_truncated(self):
        self.source.write_text(json.dumps({'count': 'é' * 1500, 'cache': None}))
        self.write_plan(sources=[{'name': name, 'path': 'source.json', 'fields': ['count']}
                                 for name in ['first', 'second']])
        code, data = self.run_cli('--receipt', str(self.receipt))
        self.assertEqual(code, 2)
        self.assertEqual(data['availability'], 'not_returned')
        self.assertFalse(self.receipt.exists())

    def test_plan_change_invalidates_reuse(self):
        self.save_receipt()
        self.write_plan(valid_until_utc='2099-01-01T00:00:00Z')
        self.assertEqual(self.run_cli('--receipt', str(self.receipt), '--reuse')[0], 2)

    def test_receipt_cannot_replace_source(self):
        original = self.source.read_bytes()
        self.assertEqual(self.run_cli('--receipt', str(self.source))[0], 2)
        self.assertEqual(self.source.read_bytes(), original)

    def test_malformed_source_returns_a_bounded_failure(self):
        self.source.write_text('{broken')
        code, data = self.run_cli()
        self.assertEqual(code, 2)
        self.assertEqual(data['availability'], 'not_returned')

    def text_plan(self, **selector):
        self.text = self.root / 'report.md'
        self.text.write_bytes('heading\r\névidence\r\nlast\r\n'.encode('utf-8'))
        self.write_plan(sources=[
            {'name': 'usage', 'path': 'source.json', 'fields': ['count', 'cache']},
            {'name': 'report', 'path': 'report.md', **selector}])

    def test_mixed_sources_preserve_inclusive_unicode_range(self):
        self.text_plan(lines=[2, 3])
        code, data = self.run_cli('--receipt', str(self.receipt))
        self.assertEqual(code, 0)
        self.assertEqual(data['usage'], {'count': 0, 'cache': None})
        self.assertEqual(data['report']['range'], [2, 3])
        self.assertEqual(data['report']['text'], 'évidence\nlast')
        self.assertEqual(data['report']['artifact'], str(self.text))
        code, reused = self.run_cli('--receipt', str(self.receipt), '--reuse')
        self.assertEqual(code, 0)
        self.assertFalse(reused['evidence_repeated'])

    def test_text_change_outside_selection_invalidates_reuse(self):
        self.text_plan(lines=[2, 2])
        self.save_receipt()
        self.text.write_text('changed heading\névidence\nlast\n')
        self.assertEqual(self.run_cli('--receipt', str(self.receipt), '--reuse')[0], 2)

    def test_invalid_text_selectors_fail_without_receipt(self):
        for selector in ({}, {'lines': [0, 1]}, {'lines': [3, 2]},
                         {'lines': [True, 2]}, {'lines': [1, '2']},
                         {'lines': [1]}, {'lines': [1, 4]},
                         {'lines': None}, {'fields': None},
                         {'lines': [1, 2], 'fields': ['count']}):
            with self.subTest(selector=selector):
                self.text_plan(**selector)
                code, data = self.run_cli('--receipt', str(self.receipt))
                self.assertEqual(code, 2)
                self.assertEqual(data['availability'], 'not_returned')
                self.assertFalse(self.receipt.exists())

    def test_mixed_sources_obey_combined_byte_cap(self):
        self.text_plan(lines=[1, 1])
        self.text.write_text('é' * 2100)
        self.assertEqual(self.run_cli('--receipt', str(self.receipt))[0], 2)
        self.assertFalse(self.receipt.exists())

    def test_invalid_utf8_text_fails_closed(self):
        self.text_plan(lines=[1, 1])
        self.text.write_bytes(b'\xff')
        self.assertEqual(self.run_cli('--receipt', str(self.receipt))[0], 2)

    def test_text_receipt_cannot_overwrite_source(self):
        self.text_plan(lines=[1, 1])
        original = self.text.read_bytes()
        self.assertEqual(self.run_cli('--receipt', str(self.text))[0], 2)
        self.assertEqual(self.text.read_bytes(), original)

    def embedded_plan(self, value):
        self.source.write_text(json.dumps({'content': [{'type': 'text', 'text': value}]}))
        self.write_plan(sources=[{'name': 'usage', 'path': 'source.json',
                                 'json_text': 'content.0.text',
                                 'fields': ['count', 'cache', 'missing']}])

    def test_embedded_json_selection_and_source_bound_reuse(self):
        self.embedded_plan('{"count":0,"cache":null}')
        self.save_receipt()
        code, data = self.run_cli()
        self.assertEqual(code, 0)
        self.assertEqual(data['usage']['count'], 0)
        self.assertIsNone(data['usage']['cache'])
        self.assertEqual(data['usage']['missing']['availability'], 'missing')
        self.assertEqual(self.run_cli('--receipt', str(self.receipt), '--reuse')[0], 0)
        raw = json.loads(self.source.read_text())
        raw['unselected_metadata'] = 'changed'
        self.source.write_text(json.dumps(raw))
        self.assertEqual(self.run_cli('--receipt', str(self.receipt), '--reuse')[0], 2)

    def test_embedded_json_rejects_missing_nontext_or_invalid_payload(self):
        for value in (None, 0, {}, '{broken'):
            with self.subTest(value=value):
                self.embedded_plan(value)
                self.assertEqual(self.run_cli('--receipt', str(self.receipt))[0], 2)
                self.assertFalse(self.receipt.exists())
        self.source.write_text('{"content":[]}')
        self.assertEqual(self.run_cli()[0], 2)

    def test_embedded_selector_requires_json_fields_and_exact_path(self):
        for source in ({'lines': [1, 1], 'json_text': 'content.0.text'},
                       {'fields': ['count'], 'json_text': None},
                       {'fields': ['count'], 'json_text': ''}):
            self.write_plan(sources=[{'name': 'bad', 'path': 'source.json', **source}])
            self.assertEqual(self.run_cli()[0], 2)


if __name__ == '__main__':
    unittest.main()
