# Optional profile proposal helpers

agent_skills_exchange.profiles preserves the actual first-party pure helpers for
request-only frontmatter, path overrides, required plugin tool allowlists and
lean/full catalog proposals. Optional skills/plugins/apps/features/subagents and
explicit full-profile MCP names are selected from caller-provided policy, never
by scanning the home directory or loading a remote catalogue. It is not imported
by default core startup. There is no CLI, filesystem write, service/model call,
credential discovery, policy installation or active-chat reload in this module.

profiles(policy, optional_paths, memory_policy=None) returns two newly generated
TOML strings. The caller supplies optional_plugins/full_profile_plugins and any
other selected fields. Required/optional plugin/app/guidance overlap fails. Only
the original image_generation request-only feature is supported; this is not an
arbitrary security-feature toggle. Supplied plugin allowlists require a required
plugin and unique identifier names, reject disabled-tool conflicts and preserve
other settings in a supplied document. overrides similarly preserves non-enabled
fields in an existing path entry; it does not read or write host configuration.

frontmatter_requestable(text) returns transformed text without writing the skill,
preserving the body and setting disable-model-invocation:true. Host support and
reload semantics remain separately qualified; that metadata does not unload
already-read instructions or authorize a requested operation.

These are overlays/proposals, NOT replacements for a full host configuration.
Provider/auth/hook/required-control settings remain in private base configuration;
do not replace that base with a generated profile. Private plan/model-route/
MemPalace/control/write/backup adapters and their9 integration tests remain private
and unchanged. Their thin delegates and actual preservation checks belong to later
installation/caller-switch stages; these source tests do not establish that work.

If memory_tool_allowlist is present, a private memory_policy(document, policy,
full=...) callback is mandatory. Nothing guesses a service/tool list, selects
MemPalace defaults or silently drops selected memory policy. The callback must
add ordinary serializable profile data; it is trusted caller code, not an authority
verifier or a sandboxed plugin. No private memory policy/content is shipped here.
Selecting a callback does not commission a live service or grant operation rights.

Optional catalog allowances come only from explicit policy. Selecting a default
allowance also requires an explicit full allowance; the donor's implicit10000
fallback is not introduced as a product quota. These are configuration values,
not token measurements, provider accounting or claims of savings.

profile_toml renders only fresh generated data (strings, finite numbers, booleans,
lists, mappings and arrays of tables), quotes keys/strings and checks a stdlib
tomllib semantic round-trip. No tomlkit dependency is introduced. This is not a
general TOML editor: it does not preserve comments/formatting of existing files,
serialize dates/custom objects, merge credentials or validate a host's entire
configuration schema. Existing private plan formatting stays with its adapter.

236 integrated local tests on Python3.14.4/jsonschema4.19.2 pass, no skips:
220 existing,5 retained pure-profile donor tests and11 new boundary tests.
Tests cover selected surfaces, required controls, private memory callback, explicit
allowances, permission-field preservation, denylist conflicts, body preservation,
quoted/Unicode nested TOML round-trip and rejection of unsupported/nonfinite data.
No installed profile or actual host application was exercised. Required protected
Python3.12/3.14 CI and fresh remote source recovery remain delivery gates.
