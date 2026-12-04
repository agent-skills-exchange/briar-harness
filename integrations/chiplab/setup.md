# First-use setup

Read this only when setting up ChipLab. Execute setup only when requested and
authorized, not automatically on skill load. This guide targets Ubuntu 24.04
x86_64. Other hosts need their own reviewed installation procedure.

An agent should perform these steps when the user requests installation and
the host's applicable authorization covers them. The terminal commands below
are the reproducible procedure, not a requirement for the human to do routine
installation work. Reuse valid scope; request a single bounded amendment only
for genuinely uncovered local software/toolchain changes. Do not make absent
account credentials a reason to postpone local prerequisites, and do not infer
permission for account or credential operations from installation permission.

## What to install

For the client, use the pinned **ChipLab CLI 0.1.1** prebuilt Linux x86_64
binary. It needs no local Rust compiler, Deno, MCP server or Briar runtime.
For provisioning, the commands below use Bash, HTTPS certificates, curl, tar
and coreutils (`sha256sum`, `mktemp`, `install`, `mkdir`). If absent, the
corresponding Ubuntu packages are `bash ca-certificates curl tar coreutils`;
their installation through the operator's approved package manager is separate
from the commands below. System packages remain distribution-managed, not
vendored or silently installed by this skill.

Run the following in a trusted terminal after approving the software setup.
The archive identity is also recorded in [upstream.lock.json](upstream.lock.json).
The commands verify the exact archive before extraction, reject unexpected
members/types, preserve its MIT licence and refuse an existing destination.
They install only under the current user's home and do not change PATH or
host/MCP configuration.

```bash
(
  set -euo pipefail
  task_download_dir=$(mktemp -d)
  task_cli_dir="$HOME/.local/opt/chiplab-cli/0.1.1"
  task_archive="$task_download_dir/chiplab-cli.tar.gz"
  curl --fail --show-error --silent --location --proto '=https' --proto-redir '=https' \
    --output "$task_archive" \
    https://github.com/veecle/chiplab-cli/releases/download/v0.1.1/chiplab-cli-x86_64-unknown-linux-musl.tar.gz
  printf 'd209bd8b3242448b54918864ee9f9ca272564d787f130d9784900ab316ae747d  %s\n' \
    "$task_archive" | sha256sum --check
  test "$(tar -tzf "$task_archive")" = "$(printf 'LICENSE\nchiplab-cli')"
  tar -tvzf "$task_archive" | awk \
    'substr($1,1,1)!="-" {bad=1} END {exit bad}'
  tar --extract --gzip --file "$task_archive" --directory "$task_download_dir" \
    --no-same-owner --no-same-permissions
  mkdir -p "$HOME/.local/opt/chiplab-cli"
  mkdir "$task_cli_dir"
  install -m 0755 "$task_download_dir/chiplab-cli" "$task_cli_dir/chiplab-cli"
  install -m 0644 "$task_download_dir/LICENSE" "$task_cli_dir/LICENSE"
  "$task_cli_dir/chiplab-cli" --version
  "$task_cli_dir/chiplab-cli" run-test-suite --help
  printf 'Client directory: %s\nDownload retained: %s\n' \
    "$task_cli_dir" "$task_download_dir"
)
```

Expected version: `chiplab-cli 0.1.1`. These help/version checks are local;
they do not authenticate or submit a simulation. An existing version directory
requires integrity/drift inspection, not overwrite or deletion. A failed setup
can leave that directory partially populated; inspect the saved error before
retrying. The temporary download is retained for inspection; no cleanup or
permanent connection is scheduled.

For later runs, use the full client path rather than changing shell profiles:

```sh
"$HOME/.local/opt/chiplab-cli/0.1.1/chiplab-cli" --version
```

## Account, project and credential

Sign in or create an account at [veecle.ai](https://veecle.ai), then select the
intended account and a dedicated trial project. Keep its non-secret project ID.
Provision a CLI token through the current supported account UI/documentation;
MCP OAuth login is not a CLI credential. If token issuance or project selection
is unclear, obtain the current vendor instructions rather than guessing a UI
route or calling its internal API. Do not buy credits or switch billing accounts
without the operator's direction.

Tell the agent only the project ID and the host-approved credential reference,
never the secret itself. Use the existing secret store/runner for agent-run
tests. If the operator runs a test manually, a hidden prompt in their existing
trusted terminal can supply the credential to just the client process:

```bash
(
  set +x
  trap 'unset task_chiplab_token' EXIT
  read -r -s -p 'ChipLab CLI token: ' task_chiplab_token || exit 1
  printf '\n'
  test -n "$task_chiplab_token" || exit 1
  CHIPLAB_TOKEN="$task_chiplab_token" CHIPLAB_URL=https://chiplab.veecle.ai \
    "$HOME/.local/opt/chiplab-cli/0.1.1/chiplab-cli" run-test-suite \
      --project "${CHIPLAB_PROJECT_ID:?set the intended project ID}" \
      --firmware "${CHIPLAB_ELF:?set the ELF path}" \
      --test-suite "${CHIPLAB_TEST_SUITE:?set the TypeScript suite path}" \
      --board "${CHIPLAB_BOARD_JSON:?set the confirmed board definition path}" \
      --download-dir "${CHIPLAB_NEW_ARTIFACT_DIR:?set a new private directory}" \
      --json
)
```

This command submits files and may consume credits. Do not run it before the
upload/credit permission, input checks, private output directory and execution
deadline in [SKILL.md](SKILL.md) are established. Parameter presence is not path
validation or authorization. Environment injection is not protection against
a compromised host or another privileged local process. Do not export the
credential into a long-lived shell, put it in a literal command/config file,
or paste it into chat. Subshell exit releases this shell variable; it does not
revoke the provider credential or cancel an already submitted remote job.

## nRF52840 DK firmware prerequisite

The client executes an existing ELF; it does not supply a firmware toolchain.
For a Rust bare-metal nRF52840 DK example, provision Rust/Cargo through the
firmware project's approved, versioned toolchain. If Rustup is already present,
the required target is:

```sh
rustup target add thumbv7em-none-eabihf
```

Install it for the toolchain selected by that project; this command otherwise
uses the active default. Installing the target alone does not install Rust or
prove the firmware builds. The firmware repository owns its source revision,
Cargo lock and build instructions; those tools are not required merely to
read this skill or run a prebuilt ELF. Do not execute an unreviewed installer
copied from remote documentation.

For the first smoke test, confirm that the selected nRF52840 board definition
captures the example's UART, then assert that the run produces `Hello world!`.
See [reference.md](reference.md) for the known UART pins and the unresolved
simulator UART-name requirement. There is no physical-DK prerequisite and no
flashing step. Later behavioural regression tests should include a negative
control rather than treating a greeting as full firmware acceptance.

## Finish

There is no `codex mcp add`, MCP login, global server entry, daemon or background
watcher in this procedure. The CLI exists on disk between uses but connects only
when invoked. The service may retain uploads/results under its own policy;
client exit is not deletion or remote cancellation. Keep the binary available
without loading the skill, and load the skill only for the selected task.

Assisted-by: Briar
