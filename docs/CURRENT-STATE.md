# Current capabilities and limits

Status checked against the public documentation and the migration work record
on 8 December 2026. This is a guide to choosing what to use, not a migration diary
or a claim that every published component is ready for production.

## Choose the route for your task

| You want to… | Available starting point | Boundary |
| --- | --- | --- |
| Try an instruction-only skill | [First-task guide](GETTING-STARTED.md) and [skill catalogue](../README.md#skills) | Inspect the exact package first. Loading, prerequisites and permission remain separate host responsibilities. |
| Describe dependencies and plan a selection | [Commands](SKILL-COMMANDS.md): `validate` and `plan` | Local metadata checks and plans do not install or activate anything. |
| Retrieve and verify pinned source | [Cache commands](SKILL-COMMANDS.md): `fetch` and `verify-cache` | Retrieved bytes remain inactive; verification is not admission. |
| Prepare host-specific setup | [Host onboarding](HOST-ONBOARDING.md) and `onboarding-plan` | Codex, Claude Code and Cursor paths are documented conventions, not equivalent live-tested integrations. No verified ChatGPT installation route is supplied. |
| Inspect a package | [Inspection evidence](INSPECTION-EVIDENCE.md) and [managed inspection](MANAGED-INSPECTION.md) | Scanner/runtime prerequisites and trusted evidence must be separately provisioned. Missing, failed, incomplete or blocking inspection prevents admission. |
| Plan an update | [Update planning](UPDATE-PLANNING.md) | Compares cached pinned versions and detects drift; does not fetch the latest version, apply updates or prove rollback. |

## What published source does—and does not—mean

The catalogue links independent public collections with explicit dependencies
and immutable source references. Source publication, offline checks, installed
host routing and successful real-world use are different states. Read the
selected package’s qualification notes rather than treating the entire catalogue
as an installed or fully qualified bundle.

The [pinned package snapshot](../releases/marketplace-2026.12.07/README.md)
contains 92 selectable package records from eleven collections. Its successful
manifest/cache and dependency-planning checks are not 92 scanner admissions or
92 commissioned integrations. Those pins identify the snapshot, not an assertion
that it contains every collection’s latest development source.

Some reusable helpers and their host adapters still need complete public source,
dependency and recovery qualification. Do not assume a published instruction
includes every service, private adapter or runtime it refers to. Diagnostics and
media/capture components need their own exact-package checks; source availability
does not establish general recorder, remote-capture or cross-platform support.

## Before relying on it

- **Your host:** confirm the supported loading mechanism and actual tool versions.
  Existing chats are not proved to reload when files change.
- **Your environment:** provision only the selected skill’s declared requirements.
  Credentials, personalisation and site configuration remain private.
- **Your checks:** retain provenance, inspection, permission and recovery controls.
  A model’s assessment or a package hash cannot replace them.
- **Your first result:** start with the [harmless sample](GETTING-STARTED.md#4-try-a-safe-first-task)
  and assess the output before using the skill on consequential work.

The harness is not yet a turnkey replacement for a live deployment. Automatic
activation, complete clean-host installation, universal private-companion
resolution and interrupted-update recovery are not established here. Keep a
working setup until its replacement has been qualified for your actual needs.

For exact command behaviour and remaining gates, use the
[command reference](SKILL-COMMANDS.md) and the selected package’s own README.

Assisted-by: Briar
