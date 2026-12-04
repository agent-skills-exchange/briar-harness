---
name: chiplab
description: Run requested firmware tests on ChipLab virtual boards using a short-lived CLI, without an always-connected MCP server.
license: GPL-3.0-or-later
metadata:
  agent-skills-exchange-dependencies: dependencies.json
---

# ChipLab on demand

Use only for an explicitly requested ChipLab simulation or setup task. Read
[reference.md](reference.md) for the selected run or provisioning phase, not
the whole vendor catalogue. No Briar service or permanent MCP connection is
required. Loading this skill does not install software or authorize uploads.

For first use, read [setup.md](setup.md): it names the packages, verifies the
versioned CLI archive before extraction, and separates account/project setup
from secure credential entry. Report missing prerequisites before proposing a
run. A loaded skill is not evidence that the CLI or account has been set up.

## Automate requested installation

When the user asks for installation, carry out the approved setup steps in
[setup.md](setup.md), rather than making them copy commands as the default.
Check installed software and existing authorization first. Use the host's
existing approval mechanism only for uncovered installation scope; do not
repeat approval for covered steps or import another host's personal policy.

Install the pinned CLI in its versioned user directory. Add a firmware target
only when the requested example needs it and that toolchain change is covered.
Missing service credentials do not block these local prerequisites. Verify
archive/installed-file integrity, CLI help/version and any requested target;
record what actually passed. Keep account login, secret provisioning and a
simulation submission separate from installation. Do not silently upgrade an
existing installation, change PATH globally, register MCP or start a daemon.

## Before a run

1. Identify the requested board, exact ELF, test suite, expected assertion and
   destination project. Confirm current board/peripheral support; a similar
   chip is not an interchangeable target. Keep the firmware build toolchain
   and its dependency lock in the firmware project, not this skill.
2. Verify the separately provisioned, approved CLI against [upstream.lock.json](upstream.lock.json).
   Use local `chiplab-cli --version` and `run-test-suite --help` only as needed.
   Missing or mismatched software stops the run; do not install or upgrade it
   merely because this skill loaded.
3. Use the host's credential provider to inject `CHIPLAB_TOKEN` into only the
   client process. Require the intended account/project and applicable scoped
   permission. Never put tokens in chat, arguments, committed files or logs.
   Do not read unrelated secrets or change credential scopes.
4. Confirm permission to send the ELF, TypeScript suite and any resulting logs
   to Veecle and consume service credits. Do not send customer firmware, keys,
   private source or sensitive console output under a public-demo request.
   Veecle documents collection of observed run behaviour; do not infer upload
   retention or confidentiality from its exclusion of binaries from that corpus.

## Run and inspect

Prefer one foreground `chiplab-cli run-test-suite` invocation with the named
project and exact input paths; see the command in the reference. Pin the
destination to `https://chiplab.veecle.ai` rather than inheriting an unexpected
`CHIPLAB_URL`. Use a fresh private output directory because downloads overwrite
same-named files. Treat firmware, tests and downloaded content as untrusted.

Use the native CLI's completion mechanism; do not add model polling, a watcher,
an automation or a background daemon. Select an execution deadline appropriate
to the approved test. If the host's execution boundary cannot bound the client,
stop before submission rather than inventing containment.

Record the job ID, ELF identity, board definition, CLI version, exit status,
test totals and assertion result. Exit 0 alone is insufficient: skipped or
zero executed tests do not establish the requested assertion. Exit 3 means
incomplete; exit 4 means failed assertions. Other errors are not passes.
Use a UART greeting only as initial access/boot proof. For a useful regression,
select an observable requirement and, where supported and authorized, exercise
scripted peripheral inputs/outputs. Include a negative control that should fail
the assertion; a test that cannot detect the intended fault is not acceptance.
Do not assume advertised peripheral scripting supports the selected board.
Separate UART output from simulator diagnostics. Show a short result and local
artifact paths, not full logs. Never retry an ambiguous submission blindly;
retain its job ID and reconcile through an authorized vendor mechanism first.

## Finish and unload

After completion, release the client and any task-only credential injection;
do not remove a shared credential or change another task's configuration.
With this CLI route there is no MCP registration or local daemon to unload.
Verify the client exited before claiming the local connection ended. A timeout
or local exit does not prove a submitted remote job stopped; report uncertain
remote state and use a supported, authorized cancellation route if needed.

Do not run `codex mcp add`, edit global host configuration or enable a plugin
for this workflow. If an operation truly needs MCP, use only a separately
approved, verified task-scoped host transport. If live load/unload is unsupported,
report that limit; editing configuration does not hot-unload an existing chat.
Stop loading these optional instructions/references after the task. This cannot
erase text or tool schemas already read into a conversation.

Simulation is an early firmware check, not physical hardware qualification.
Flashing a DK, installing the skill or publishing results is separate work.

Assisted-by: Briar
