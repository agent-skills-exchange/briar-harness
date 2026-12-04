# ChipLab skill — optional candidate

An independently loadable Agent Skill for requested ChipLab firmware tests.
The normal route uses Veecle's CLI for one foreground run, not a permanently
registered MCP server. Nothing here changes host configuration, starts a
service, installs a tool or uploads firmware automatically.

Read `SKILL.md` only when selecting ChipLab for a task. Keep this directory
outside always-loaded core and native discovery paths until the intended
installation has passed its host's inspection and admission process. This
package has no dependency on Briar, another skill or a particular editor.
It is a package in the public catalogue repository, not a core runtime feature.

## Setup and dependencies

`dependencies.json` separates instruction-only guidance from the optional
`cli-run` feature. The declared CLI platform is Ubuntu 24.04 Linux x86_64;
other vendor platforms have not been qualified here. A prebuilt, separately
approved CLI avoids adding Rust or Deno to the local runtime. Firmware builds
need their own project-specific tools and locked dependencies. TypeScript tests
execute remotely in the vendor service; that runtime is provider-managed.

For CLI provisioning, authentication and exact command syntax, read the matching
section of `reference.md`. `upstream.lock.json` identifies the upstream release,
source commit, Linux archive digest and upstream Cargo dependency lock. These
are reproducible source/download references, not an audit or execution grant.
The vendor service itself is mutable and cannot be pinned by this package.

No credentials, account/project IDs or private host settings are distributed.
Operators retain credentials in their own approved secret store and separately
recover its configuration. The CLI client needs a personal access token;
MCP OAuth login is neither required nor substituted for that token here.

## Validation and limits

From the repository root:

```sh
PYTHONPATH=src python3 -m agent_skills_exchange validate integrations/chiplab/dependencies.json
PYTHONPATH=src python3 -m unittest discover -s tests -p test_skill_chiplab.py
```

Offline tests check metadata, locked references and the documented no-global-MCP
boundary. They do not execute the CLI, authenticate, upload firmware, validate
UART support or prove host load/unload. Live nRF52840 DK simulation, physical-DK
comparison, independent review, CI and activation remain separate acceptance
steps. Missing live access is not a successful simulation.

Original text is GPL-3.0-or-later under the repository LICENSE. Veecle's CLI and
examples remain upstream under MIT; no upstream implementation is vendored.

Assisted-by: Briar
