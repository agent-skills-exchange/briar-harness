# Optional advisory-hook responses

`agent_skills_exchange.hook_responses` preserves the JSON response handling from
existing advisory Cursor tool-I/O, subagent and stop-hook adapters. It is an
optional standard-library module, not imported by default startup. It does not
install or execute a hook, run a checker, read a dashboard or send a notification.

```python
from agent_skills_exchange.hook_responses import permission_response

response = permission_response('{"permission":"deny","user_message":"reason"}')
assert response["permission"] == "deny"
```

`permission_response(payload)` retains an exact `permission: "deny"` object's
fields; other responses, malformed JSON and non-object JSON become advisory
`{"permission": "allow"}`. This is the legacy fail-open behaviour, not a
recommended security control. Never feed an authority verifier's output through
this reducer or use its allow result as permission to execute an operation.
Mandatory authorization must fail closed in a separate verified control.

`followup_response(payload)` retains the legacy truth-testing of `ok` and
`action.should_followup`, returning a trimmed non-empty string from
`action.followup_message`, or `{}`. These fields are not validated authority or
proof of consent. The caller must enforce notification policy and the host's
native follow-up restriction. The module does not schedule another turn.

`legacy_prompt_response()` always returns `{"continue": True}`. The retired
prompt-blocking route is not reactivated. Returned objects are fresh per call.

Input must already have been acquired under the caller's explicit byte and
workload limits. The reducers preserve legacy Python JSON parsing, not a strict
JSON/finite-number validation contract or a redaction boundary. Denial fields
can contain private checker text: callers own its permitted destination. No
default provider, credential, home directory, subprocess or installation is used.

## Private adapters and installation limits

Host event registration, executable paths, timeout policy, post-tool observations,
native permission-hook invocation, project preflight dispatch, notification
routing and dashboard/checker policy stay with separately configured adapters.
Do not install an advisory fail-open wrapper as a mandatory gate. No real host,
permission service or notification integration has been qualified here.

Evidence instruction bindings are also separate from these response reducers.
An old all-symlink installer is not a compatible replacement for a host requiring
a byte-identical regular-file rule projection. Preserve current host rules and
before-images; verify the selected host's actual integration in its authorised
installation phase. This module neither copies nor links instructions.

Do not copy an author's complete global instruction file into a public template:
it mixes private identity, authority, paths and site policy. Use the existing
public product and setup contracts, with local instructions held separately.

Compatibility tests retain the original embedded permission/follow-up parsers
and compare representative successful, invalid and fallback inputs. They do not
claim that a live host has loaded the new module. Private callers still use
their existing implementations until a separately verified caller switch.
