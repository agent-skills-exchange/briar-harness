# Explicit local discovery

The optional standard-library module `agent_skills_exchange.discovery` extracts
the existing local metadata/alias/profile-proposal mechanism. It does not
activate skills, edit configuration, install packages, evaluate permission or
change a running chat's catalogue. Private host profiles and mandatory controls
remain separately owned. This source extraction is not an installed cutover.

Provide a base directory and a private JSON layout containing skill_roots,
required_skill_names and optional_skill_names. Optional codex_homes names the
directories containing config.toml, lean.config.toml and full.config.toml for
read-only drift checks. Optional host_loader_pairs explicitly pairs loader_root
and package_root: prefer the private loader only when its matching public body
exists. There are no built-in author-specific roots, public collection defaults,
plugin cache locations or private configuration discovery.

```json
{
  "skill_roots": ["entrypoints", "local-skills"],
  "required_skill_names": ["example-core"],
  "optional_skill_names": ["example-domain"],
  "host_loader_pairs": [{"loader_root": "private-loaders", "package_root": "packages/example/skills"}],
  "optional_plugin_skill_globs": ["plugins/cache/vendor/example/*/skills/*/SKILL.md"],
  "codex_homes": ["editor"]
}
```

From a provisioned Python3.12+ checkout, with source imports available:

```text
python3 -m agent_skills_exchange.discovery --base /explicit/root --layout /explicit/private-layout.json --name example-domain
python3 -m agent_skills_exchange.discovery --base /explicit/root --layout /explicit/private-layout.json --query firmware
python3 -m agent_skills_exchange.discovery --base /explicit/root --layout /explicit/private-layout.json --check
python3 -m agent_skills_exchange.discovery --base /explicit/root --plugin-cache /explicit/cache --name example:skill --marketplace vendor
```

Lookup returns name/path/description metadata, never a skill body. It reads local
entrypoint files to parse headers, not only file metadata. Query/name results
retain the original8-row/4000-byte response bound and report total/returned;
this bounds displayed results, not acquisition or total discovery work.
Returned descriptions and paths remain untrusted data. Plugin resolution fails
on multiple canonical versions; an exact supplied marketplace can disambiguate
providers. Existence says nothing about plugin enablement or active-chat reload.

Library discovery_states returns per-path proposed booleans. One canonical
owner is selected per name; logical/canonical aliases agree, copied package
bodies and fixture routes stay suppressed, and directory cycles are avoided.
Required names must exist and cannot also be optional. Unlisted package names
are disabled, not silently promoted to core; a full proposal enables only the
explicit optional set and configured optional plugin patterns. Never use the
word required in an untrusted layout as proof that a security control may be
removed or that this is the correct host policy.

repair_text is a pure TOML-to-TOML proposal function. It preserves comments,
other skill fields and all non-discovery configuration, rejects duplicate or
unsupported managed tables and checks the parsed result against the expected
document. plan only reads named configuration files and returns proposals;
the CLI --check emits drift count/paths, not their potentially private contents.
No --apply route is shipped. A separately authorised, drift-checked host adapter
must verify source, admission, before-images and live scope before any write.
Proposals are not safe-to-apply tokens; files can change after planning.

Layout paths reject absolute and parent traversal entries, but roots and
symlinks are host-selected and can resolve outside the base. This is not a
filesystem sandbox, package verifier, catalogue authority or a containment
boundary. The caller owns resource bounds, trusted acquisition and privacy.
Missing/invalid inputs return2; lookup absence or detected drift returns1;
success returns0. Nothing unloads instructions already read by a running model.
