"""Compatibility with original embedded hook snippets and failure fallbacks."""
import json
import subprocess
import sys
import unittest

from agent_skills_exchange.hook_responses import (
    followup_response, legacy_prompt_response, permission_response,
)
from hook_response_donors import FOLLOWUP, FOLLOWUP_EMITTER, PERMISSION, SUBAGENT


def original(snippet, payload, fallback):
    result = subprocess.run(
        [sys.executable, "-B", "-c", snippet], input=payload,
        capture_output=True, text=True, check=False,
    )
    if result.returncode or not result.stdout.strip():
        return fallback
    return json.loads(result.stdout)


class HookResponseTests(unittest.TestCase):
    def test_permission_matches_both_original_adapters(self):
        payloads = ["", "{", "null", "[]", "false", "42", '"text"',
                    '{}', '{"permission":"allow","extra":1}',
                    '{"permission":"DENY"}', '{"permission":true}',
                    '{"permission":"deny","agent_message":"explanation","extra":[1]}']
        for snippet in (PERMISSION, SUBAGENT):
            for payload in payloads:
                with self.subTest(payload=payload, snippet=snippet):
                    self.assertEqual(permission_response(payload),
                                     original(snippet, payload, {"permission": "allow"}))

    def test_followup_matches_original_parser(self):
        values = [None, [], False, 42, "text", {}, {"action": "bad"},
                  {"ok": True, "action": {"followup_message": 123}},
                  {"ok": True, "action": {"should_followup": True,
                                           "followup_message": "  explain\nthis  "}},
                  {"ok": True, "action": {"should_followup": True,
                                           "followup_message": '  café "quoted"\nline  '}},
                  {"ok": "legacy-truthy", "action": {"should_followup": [1],
                                                      "followup_message": " hello "}}]
        for payload in ["", "{"] + [json.dumps(v) for v in values]:
            with self.subTest(payload=payload):
                # The original first snippet prints plain text; the wrapper
                # passes it through the separately preserved JSON emitter.
                result = subprocess.run([sys.executable, "-B", "-c", FOLLOWUP],
                                        input=payload, capture_output=True, text=True)
                message = result.stdout.strip() if result.returncode == 0 else ""
                expected = original(FOLLOWUP_EMITTER, message, {}) if message else {}
                self.assertEqual(followup_response(payload), expected)

    def test_deny_preserves_details(self):
        value = {"permission": "deny", "user_message": "reason", "extra": [1, 2]}
        self.assertEqual(permission_response(json.dumps(value)), value)

    def test_allow_discards_untrusted_extras(self):
        self.assertEqual(permission_response('{"permission":"allow","extra":1}'),
                         {"permission": "allow"})

    def test_non_object_is_advisory_allow(self):
        for payload in ('null', '[]', '1', 'true', '"deny"'):
            self.assertEqual(permission_response(payload), {"permission": "allow"})

    def test_invalid_utf8_is_advisory_allow(self):
        self.assertEqual(permission_response(b'\xff'), {"permission": "allow"})

    def test_invalid_utf8_has_no_followup(self):
        self.assertEqual(followup_response(b'\xff'), {})

    def test_followup_requires_all_legacy_fields(self):
        complete = {"ok": True, "action": {"should_followup": True,
                                           "followup_message": " hello "}}
        self.assertEqual(followup_response(json.dumps(complete)), {"followup_message": "hello"})
        for field in ("should_followup", "followup_message"):
            value = {"ok": True, "action": dict(complete["action"])}
            del value["action"][field]
            self.assertEqual(followup_response(json.dumps(value)), {})
        del complete["ok"]
        self.assertEqual(followup_response(json.dumps(complete)), {})

    def test_whitespace_followup_is_empty(self):
        self.assertEqual(followup_response(json.dumps({
            "ok": True, "action": {"should_followup": True, "followup_message": " \n "}})), {})

    def test_non_string_followup_is_empty(self):
        for message in (1, True, ["text"], {"text": "value"}):
            self.assertEqual(followup_response(json.dumps({
                "ok": True, "action": {"should_followup": True,
                                         "followup_message": message}})), {})

    def test_inert_prompt(self):
        self.assertEqual(legacy_prompt_response(), {"continue": True})

    def test_results_are_fresh_objects(self):
        for function, args in ((permission_response, ("{}",)),
                               (followup_response, ("{}",)),
                               (legacy_prompt_response, ())):
            first = function(*args)
            first["changed"] = True
            self.assertNotIn("changed", function(*args))

    def test_import_has_no_host_io(self):
        script = '''
import builtins, subprocess, socket
def forbidden(*args, **kwargs):
    raise AssertionError("host access attempted")
builtins.open = forbidden
subprocess.run = forbidden
socket.socket = forbidden
from agent_skills_exchange import hook_responses
assert hook_responses.legacy_prompt_response() == {"continue": True}
'''
        result = subprocess.run([sys.executable, "-B", "-c", script], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
