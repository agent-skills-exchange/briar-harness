"""Offline live-stdin checks for explicit embedded JSON reduction."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

MODULE = 'agent_skills_exchange.bounded_evidence'


class BoundedEvidenceTests(unittest.TestCase):
    def run_cli(self, raw, *args):
        result = subprocess.run([sys.executable, '-m', MODULE, '-', '--source-bytes', str(8 * 1024 * 1024), '--output-bytes', '4096', *args],
                                input=raw, capture_output=True, timeout=10)
        self.assertLessEqual(len(result.stdout), 4096)
        return result.returncode, json.loads(result.stdout)

    def envelope(self, value):
        return json.dumps({'content': [{'type': 'text', 'text': value}]}).encode()

    def test_explicit_envelope_keeps_zero_null_missing_and_unicode(self):
        code, data = self.run_cli(self.envelope('{"count":0,"cache":null,"name":"é"}'),
                                  '--json-text', 'content.0.text',
                                  '--fields', 'count', 'cache', 'missing', 'name')
        self.assertEqual(code, 0)
        self.assertEqual(data['count'], 0)
        self.assertIsNone(data['cache'])
        self.assertEqual(data['missing']['availability'], 'missing')
        self.assertEqual(data['name'], 'é')

    def test_invalid_embedded_values_fail_nonzero(self):
        for value in (None, 0, {}, '{broken'):
            with self.subTest(value=value):
                code, data = self.run_cli(self.envelope(value), '--json-text',
                                          'content.0.text', '--fields', 'count')
                self.assertEqual(code, 2)
                self.assertEqual(data['availability'], 'not_returned')

    def test_missing_envelope_path_fails_nonzero(self):
        code, data = self.run_cli(b'{"content":[]}', '--json-text',
                                  'content.0.text', '--fields', 'count')
        self.assertEqual(code, 2)
        self.assertEqual(data['availability'], 'not_returned')

    def test_ordinary_json_fields_still_work_without_unwrapping(self):
        code, data = self.run_cli(b'{"count":0}', '--fields', 'count', 'missing')
        self.assertEqual(code, 0)
        self.assertEqual(data['count'], 0)
        self.assertEqual(data['missing']['availability'], 'missing')

    def test_large_unicode_selection_returns_notice_within_byte_cap(self):
        code, data = self.run_cli(self.envelope(json.dumps({'value': 'é' * 3000})),
                                  '--json-text', 'content.0.text', '--fields', 'value')
        self.assertEqual(code, 0)
        self.assertEqual(data['availability'], 'not_returned')

    def test_plain_text_range_still_works(self):
        code, data = self.run_cli('heading\névidence\nlast'.encode(), '--lines', '2', '2')
        self.assertEqual(code, 0)
        self.assertEqual(data['text'], 'évidence')


if __name__ == '__main__':
    unittest.main()
