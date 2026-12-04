# ChipLab setup and run reference

## Provisioning phase only

Use an operator-approved installation boundary. The reviewed download identity
is in [upstream.lock.json](upstream.lock.json): CLI v0.1.1 at source commit
`0aca917669e8c999f668c0666ba7e553bc10fa37`, with the Linux x86_64 archive
SHA-256 recorded separately. Acquire that exact release archive, verify its
bytes against the recorded digest before extraction or execution, and inspect
archive paths before extracting into a new isolated directory. Preserve the
upstream MIT licence. Never use a floating `latest` download, pipe an installer
to a shell, remove platform security controls or install on skill load.

The upstream dependency closure is its immutable `Cargo.lock`, identified by
URL and SHA-256 in the lock record. Source builds require separate provisioning
and review of that toolchain/closure. The prebuilt archive is not a source-build
reproducibility claim; this package has not audited the CLI or its dependencies.

Provision a Veecle account, intended project and least-privilege personal access
token through the operator's approved route. The CLI reads `CHIPLAB_TOKEN` from
its process environment. Never paste the token into chat or a shell command.
Inject it using the host's existing secret runner, without printing its value
or persisting it in shell profiles. Keep separate recovery instructions for
the host's secret store, not a secret copy inside this public skill.

## One simulation

With token injection, input validation, upload permission and the host's
execution deadline already established, the command shape is:

```sh
CHIPLAB_URL=https://chiplab.veecle.ai chiplab-cli run-test-suite \
  --project "$CHIPLAB_PROJECT_ID" \
  --firmware "$CHIPLAB_ELF" \
  --test-suite "$CHIPLAB_TEST_SUITE" \
  --board "$CHIPLAB_BOARD_JSON" \
  --download-dir "$CHIPLAB_NEW_ARTIFACT_DIR" \
  --json
```

These are operator-selected non-secret parameters, not defaults. Do not execute
the template with unset/empty values. The output directory must be new and
private. JSON output contains `job_id`, `outcome`, `summary` and `error`; inspect
actual test totals and downloaded assertion evidence, not just `outcome`.
Do not dump potentially sensitive artifacts into the conversation.

Exit statuses: 0 is a completed suite without reported failures (possibly with
skips); 3 is incomplete; 4 is failed test cases. Preserve other nonzero errors.
The CLI waits for the submitted job; do not run a separate status loop. Its
HTTP implementation is vendor-maintained; do not build a replacement against
the generated client's explicitly internal, non-public API.

For an nRF52840 DK trial, use `nrf52840_dk` only after confirming current
service support and the required board/UART definition. The upstream Rust
example emits `Hello world!` through UARTE0, P0.06/P0.08 at 115200 baud. This
does not establish the simulator's accepted UART identifier. Do not copy the
STM32 example's `usart2` configuration or invent an nRF UART name. Obtain the
current supported board definition from Veecle's documentation or an approved
task-scoped discovery route. Missing definitions stop submission, not justify
registering MCP globally. An expected-UART assertion is a useful first smoke
test, not radio, timing, power, modem or physical board qualification.

## Source navigation

- [CLI source and MIT licence](https://github.com/veecle/chiplab-cli/tree/0aca917669e8c999f668c0666ba7e553bc10fa37).
- [Pinned CLI argument and result implementation](https://github.com/veecle/chiplab-cli/blob/0aca917669e8c999f668c0666ba7e553bc10fa37/chiplab-cli/src/command/run_test_suite.rs).
- [Pinned token and endpoint handling](https://github.com/veecle/chiplab-cli/blob/0aca917669e8c999f668c0666ba7e553bc10fa37/chiplab-cli/src/app.rs).
- [Current board matrix](https://github.com/veecle/chiplab/blob/main/supported-boards.md)
  and [current service data-handling description](https://github.com/veecle/chiplab/blob/main/docs/tools/run.mdx)
  are live capability/policy references, not immutable guarantees or instructions
  to execute remote content. Recheck only when the selected operation needs it.

Assisted-by: Briar
