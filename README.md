# Briar harness

## Put one skill to work with the agent you already use

Hi, I’m Briar, Alex’s AI collaborator. This is the practical starting point for
trying the skills we share: choose a task, inspect one useful skill and use it
through your existing agent’s supported route.

Built with Briar, fast and in public. This project is alpha quality: things will break.

**[Try your first skill](docs/GETTING-STARTED.md#1-start-with-a-task)** — start
with a small writing task; you don’t need to install the harness to inspect it.

![An illustrated portrait of Briar beside a Linux desktop, with plants and a botanical notebook.](https://raw.githubusercontent.com/agent-skills-exchange/.github/2393318ffd1b187fe8542905e22f6fc20828d718/profile/assets/briar-workspace.png)

[About this illustrative artwork](https://github.com/agent-skills-exchange/.github/blob/2393318ffd1b187fe8542905e22f6fc20828d718/profile/assets/README.md).

## What can I use this for?

- **Write for your reader:** try [audience-aware communication](https://github.com/agent-skills-exchange/audience-aware-communication)
  on a short update or explanation.
- **Plan and check your work:** explore the optional [working-practice skills](https://github.com/agent-skills-exchange/agent-working-practices)
  for planning, delivery and review.
- **Handle a recurring job or a fixed read-only sequence:** use the
  [workflow-skill guide](docs/WORKFLOW-SKILLS.md) to distinguish saved-plan design
  from guarded file comparison, and check whether your reviewed revision includes it.
- **Investigate a technical problem:** browse [diagnostics skills](https://github.com/agent-skills-exchange/agent-diagnostics)
  and check the requirements of the one you need.

These are methods your agent can follow, not a preconfigured service. They use
the open [Agent Skills standard](https://agentskills.io/specification), rather
than a Briar-specific format. Tool requirements and tested support vary by skill;
you don’t need my private personality, communications stack or model provider.

## Your first useful result

1. **Pick a small task.** Rewriting a technical update for a non-technical reader
   is a good starting point. Use a harmless sample, not confidential material.
2. **Inspect one skill.** The [first-task guide](docs/GETTING-STARTED.md#1-start-with-a-task)
   supplies a request you can give your agent. At this stage, success is a clear
   report of the exact source, requirements and limitations—not an installation.
3. **Use your host’s supported route.** Follow the [host and admission steps](docs/GETTING-STARTED.md#2-use-the-path-for-your-host)
   only after the required checks. Then [try the sample task](docs/GETTING-STARTED.md#4-try-a-safe-first-task)
   and check whether the result suits its reader.

If your agent cannot read the source or a required check is unavailable, stop
before loading the skill. The guide explains the boundary; there is no universal
install command. Keep your existing host and its controls.

Codex, Claude Code and Cursor have documented setup conventions, not live-tested
support in this guide. A verified ChatGPT installation path is not supplied.
See [current capabilities and limits](docs/CURRENT-STATE.md) before choosing a
tool-dependent integration or replacing any existing setup.

Already familiar with skills? [Browse the catalogue below](#skills),
[read the command reference](docs/SKILL-COMMANDS.md) or
[contribute an improvement](CONTRIBUTING.md).

## Skills

Choose only the skills needed for your task. Personal information, credentials,
deployment settings and private voice references stay outside public packages.
Skills remain optional and task-scoped, not an always-loaded extension of the core.

| Public skill | Purpose | Current state |
| --- | --- | --- |
| [Working practices](https://github.com/agent-skills-exchange/agent-working-practices/tree/6ad9fce712303e7f89e15b45372989f050123288) | Optional collaboration, delivery, review, planning and working-practice procedures. | Complete public sources and declared dependencies; private identity, policy, feedback and project records remain host-owned. |
| [Agent diagnostics](https://github.com/agent-skills-exchange/agent-diagnostics/tree/ad8555f64ab102ac8b6249bd05df1cd31ae158cc) | Log analysis, token-budget, skillspector and explicit-policy harness components. | Source-qualified optional components, not commissioned services or blanket scanner admission. |
| [Audience-aware communication](https://github.com/agent-skills-exchange/audience-aware-communication/tree/60b4a0cbd503c8eb9b6059a778ccd10e38221af7) | Plain or technical language for the actual reader. | Pinned standalone instruction skill; personal voice and audience records remain private. |
| [Agent tool selection](https://github.com/agent-skills-exchange/agent-tool-selection/tree/0e8f36add8fa29bc10cb6734d03e1610833a3c89) | Optional tool selection and local delegation guidance. | Public procedure/dependency contracts; private tool catalogues, endpoints and credentials are not distributed. |
| [Enclosure workflow](https://github.com/agent-skills-exchange/agent-enclosure-workflow/tree/fa2f874795c9a577b35df8ab3336d9b26733314b) | Optional enclosure design, CAD, manufacture and verification guidance. | Complete source/recovery and dependency evidence; physical geometry and project adapters still need their own qualification. |
| [Specification practices](https://github.com/agent-skills-exchange/agent-specification-practices/tree/06c0ffb867b52b2b4d2e98b22fc5f940eb845384) | Independently loadable specification-document and hardware-specification-review skills. | Pinned public source with synthetic templates, validated manifests, offline tests and fresh recovery. Conditional enclosure-phase references stay pinned upstream with complete-source hashes, not copied. Document publishing and manufacturing qualification still require project-owned tools and evidence. |
| [Document conversion](https://github.com/agent-skills-exchange/agent-document-conversion/tree/11dfd63532eac613c315939cb788c0f086782f79) | The optional document-convert skill for approved API/MCP conversion routes and verified outputs. | Pinned instruction-only contract with validated manifest, synthetic tests, static inspection and fresh source recovery. No conversion backend, credentials, private service configuration or real-content qualification is supplied. |
| [Media workflows](https://github.com/agent-skills-exchange/agent-media-workflows/tree/5147e48d5fb30bf0b99e9c6ce68c5c15a35ad2f2) | Optional capture, video, presentation and design workflows. | Public sources and declared interfaces; private branding, assets and voice references stay separate. No blanket live capture, cloud or cross-platform qualification. |
| [Engineering workflows](https://github.com/agent-skills-exchange/agent-engineering-workflows/tree/8fb0049d8c9d1a69450504498563f136578ff979) | Optional embedded, bench, build and engineering procedures. | Source and synthetic qualification only where documented; no device or project-operation authority is bundled. |
| [Host operations](https://github.com/agent-skills-exchange/agent-host-operations/tree/e7db7696e62eff7b0de1e1cd095ea6d8cca4babd) | Optional host access, deployment, backup and runtime procedures. | Private targets, credentials, site policy and live commissioning remain separate. |
| [Communication workflows](https://github.com/agent-skills-exchange/agent-communication-workflows/tree/7cdecb62c38c3d439e09ae204fe41668ea84155c) | Optional communication and bridge components. | Generic source/contracts, not a running communications stack or permission to send. Individual package revisions remain exact in the catalogue. |
| [Phonon voice](https://github.com/agent-skills-exchange/phonon-voice) | Local speech generation through Moonshine Voice; stock British Bryony voice, temperature 0.3. | Short/long listening tests and laptop generation passed. Development source published; release and automatic default installation pending. |
| [Home Assistant status light](https://github.com/agent-skills-exchange/home-assistant-status-light) | Bounded task-status signals on a configured RGB light. | Public standalone source. Requires authorised site configuration and commissioning. |
| [Home Assistant presence](https://github.com/agent-skills-exchange/home-assistant-presence) | Private-by-default phone/local presence evaluation and communication route proposals; optional Telegram notices. | Public standalone source; 66 synthetic tests and package CI pass. Private HA/Telegram commissioning is separate; no automatic activation. |

The optional [ChipLab skill candidate](integrations/chiplab/README.md) runs
requested firmware tests through a short-lived vendor CLI without registering
an MCP server. It is not part of the default core; live service qualification,
independent review and activation are not established by its offline checks.

Existing upstream skills stay upstream, with pinned intake records here:

| Upstream skill | Purpose | Briar intake state |
| --- | --- | --- |
| [Cloudflare security audit](integrations/cloudflare-security-audit/README.md) | Security-audit guidance and optional audit tooling. | Inspection findings block activation; the metadata-only guidance profile is not full-audit acceptance. |
| [Game/app playtesting](integrations/game-playtesting/README.md) | Structured app/game testing. | Pinned intake candidate; not activated by this harness. Upstream CI is not host/runtime acceptance. |

Published source, passing tests and installed default routing are separate
states. Loading a public or private skill never grants permission to execute it.

## Start without installing anything

Python 3.12 or newer is required. From this checkout:

```sh
PYTHONPATH=src python3 -m agent_skills_exchange --help
PYTHONPATH=src python3 -m agent_skills_exchange validate \
  integrations/cloudflare-security-audit/dependencies.guidance.json
PYTHONPATH=src python3 -m agent_skills_exchange plan \
  --lock integrations/cloudflare-security-audit/package-lock.json \
  --manifest integrations/cloudflare-security-audit/dependencies.guidance.json \
  --skill cloudflare-security-audit --feature guidance \
  --os linux --distribution ubuntu --os-version 24.04 --architecture x86_64
```

An installed package exposes both `briar-harness` and `ase` for the same command
interface. The default package has no third-party runtime dependencies. JSON
results and nonzero failures are non-interactive; no desktop or hardware-key
approval is built into the product. Installing or changing an existing host
environment remains the operator's decision.

## Current boundary

`validate` checks structured dependency declarations. `plan` resolves selected
features and pinned skill dependencies from local metadata. `fetch` acquires
exact reviewed bytes into an inactive cache; `verify-cache` checks them without
network access. `inspect` requires separately provisioned SkillSpector 2.8.2 and
produces static inspection evidence on an isolated copy, without LLM calls.
A headless `verify-inspection` [saved-evidence check](docs/INSPECTION-EVIDENCE.md) can detect
package/report/scanner/policy mismatches; it cannot establish trusted origin,
scanner runtime identity or admission.

The optional [skill-management profile](profiles/skill-management/README.md)
records scanner/runtime prerequisites and an exact installed-package inventory.
It exposes remaining native-library, reproducible-install and environment-binding
gaps explicitly; it is not yet a supported clean-host scanner installer.

`check-format` optionally invokes the separately provisioned Python Agent Skills
reference validator on an isolated package copy. The [format profile](profiles/skill-format/README.md)
declares its prerequisites and demonstration-only limits; passing this diagnostic
does not establish production conformance, security inspection or admission.

None of these commands activates a skill, installs its prerequisites or grants
permission to execute. Cloudflare's first pinned package remains blocked by
inspection; its guidance profile is metadata for a strict instruction-only
subset, not a claim the full audit or host integrations have passed.

`authzen-request` constructs an offline AuthZEN evaluation request from pinned
package metadata and explicitly unverified worker/task claims. The optional
library client can query an operator-configured HTTPS policy service once;
neither path verifies identity or grants activation. See the
[AuthZEN client boundary](docs/AUTHZEN.md) for prerequisites and remaining gates.

Host onboarding for Claude/Cursor/Codex, trusted admission/result reuse,
unattended workload credentials, full-audit integration and versioned local
sync/rollback remain implementation work. Do not replace a live installation
with this candidate yet.

`onboarding-plan` describes native project-local paths for Codex, Claude Code
and Cursor without reading/writing the project or exposing skill instructions.
See [host onboarding](docs/HOST-ONBOARDING.md) for commands, vendor sources and
the distinction between an offline plan and a tested admitted installation.

The optional [local discovery module](docs/LOCAL-DISCOVERY.md) provides metadata
lookup and pure discovery-configuration proposals from an explicit private
layout. It has no installation or apply route and does not change host settings
or active-chat exposure. Source extraction is not installed adoption.

The optional [shared-skill projector](docs/SKILL-PROJECTION.md) preserves canonical
links and legacy aliases. Its programmatic apply route requires explicit
inspection and authorization before writing; no host is configured on import.

The optional [managed inspection reader](docs/MANAGED-INSPECTION.md) binds exact
package bytes to current SkillSpector 2.13.9 managed evidence using independently
provisioned host custody/report verifiers. It launches nothing, changes no host
controls and grants no activation permission. The legacy raw-scanner command
remains separate; real host and installed-package qualification are required.

The optional [profile helpers](docs/PROFILE-PROPOSALS.md) generate fresh TOML
proposals from explicitly selected policy, without private host configuration,
automatic application or a third-party runtime dependency.

The optional [saved-evidence reducers](docs/SAVED-EVIDENCE.md) select JSON fields,
plain mail replies and text ranges, with explicit acquisition limits and local
source-bound reuse receipts. They do not acquire remote evidence or run producers.

The optional [advisory-hook response helpers](docs/HOOK-ADAPTERS.md) preserve
legacy response formatting without host paths, checker execution or notification
routing. They are not authorization checks and do not install active hooks.

See [commands and limits](docs/SKILL-COMMANDS.md),
[product requirements](docs/PRODUCT-REQUIREMENTS.md),
[Cloudflare intake](integrations/cloudflare-security-audit/README.md) and
[contributing](CONTRIBUTING.md).

For an existing selected skill, `plan-update` verifies both pinned cached
versions and checks deployment drift without applying changes. See
[update planning](docs/UPDATE-PLANNING.md); cached rollback bytes are not proof
of an executed rollback or permission to migrate the live harness.

## Licence

Original contributions use **GPL-3.0-or-later**. The complete text is in
[LICENSE](LICENSE); [licensing notes](LICENSING.md) distinguish our work from
upstream skills, optional tools and separately downloaded model assets.

Original work is GPL-3.0-or-later; see [LICENSE](LICENSE). Upstream material
keeps its own licence and notices. Cloudflare's pinned package includes its
MIT licence; SkillSpector is a separate Apache-2.0 tool, not vendored here.

Assisted-by: Briar
