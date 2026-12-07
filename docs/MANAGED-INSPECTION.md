# Optional current managed-host inspection

`agent_skills_exchange.managed_inspection.verify_managed_inspection_evidence`
binds a verified package to an existing managed-host SkillSpector 2.13.9 custody
bundle. It is an optional stdlib-only function, not imported at core startup.
It launches no scanner, installs nothing, changes no hooks and activates nothing.
It does not replace the legacy 2.8.2 raw-scanner command or make that command
compatible with a host wrapper. Never downgrade a scanner or bypass host
containment merely to use the legacy command.

## Host boundary

The operator must separately provision and verify the host's canonical custody
checker and report validator. Supply those functions as `verify_custody(bundle)`
and `assess_report(report, maximum_score, scanner_exit)`. The former verifies the
complete linked final bundle, including snapshot and presentation artifacts;
the latter validates the actual declared analyzer work and report schema. This
module does not maintain a second scanner, duplicate that validator or import
private host modules by name. Their provenance, code/runtime identities,
filesystem custody and actual execution boundary remain host responsibilities.
No-op or boolean callbacks fail; a fabricated accepting callback can still lie.
Python callbacks are not an isolation boundary against arbitrary Python code.

The caller supplies `lock`, `cache`, absolute `bundle`, and `expected`, containing:

| Field | Independently verified operator input |
| --- | --- |
| `decision_sha256` | Exact final decision from this managed execution |
| `scanner_pin_sha256` | Approved scanner installation pin identity |
| `scanner_executable_sha256` | Approved executable identity |
| `integration_sha256` | Complete approved integration filename/hash mapping |
| `limits` | Approved managed execution limits mapping |
| `source_origin` | Exact absolute original scan target |

Do not populate expected identities from an untrusted package or self-asserted
bundle. The fields are data, not proof of their own origin. The host must verify
the actual scanner/runtime, callbacks, containment and final execution result;
an executable hash or recorded pin is not attestation of every dependency byte.
Capture the expected final decision independently after the approved execution,
not from a pending worker output. No age-based polling or repeated scan is needed:
reuse evidence only while its package, scanner, policy and execution bindings
remain valid under the host's policy.

The accepted managed-v1 artifact formats are explicit. Unknown report versions
deny; this is not a permissive version range. Both scanner pin and report must
declare 2.13.9. The source manifest, final decision, run, worker and report must
match their linked hashes, expected identities and exact cache files. Snapshot
file sizes/hashes, directory membership and modes are checked. The report's
component paths/sizes and `/mnt` source mount must match the managed snapshot
contract. The caller must enforce source custody against concurrent changes;
these checks do not make user-owned storage immutable.

## Rejection and authority

Require final accepted, stopped and runtime-removed execution, scanner/worker/job
exit zero, complete uncaveated declared work, unchanged risk limit 50 and matching
canonical host assessment. Unknown/malformed/duplicate/nonfinite reports,
partial work, exceptions/exclusions/limitations, suppressed findings or LLM usage
deny. Any reported finding requires review rather than automatic admission,
matching the managed host's `passed-static-checks` recommendation. HIGH/CRITICAL
and excessive risk remain blocked. A source-publication exception never admits
a failed package. No baseline is generated or passed by this reader.

The returned record binds the package/report/decision/scanner pin and names the
managed policy. It explicitly grants no authority, activates nothing, and does
not claim to prove expected-identity origin or scanner-runtime integrity. Those
are independently enforced host responsibilities, not editable receipt flags.

## Existing projection interface

An operator-provisioned `inspect_source(source, digest)` can call this function
after verifying package provenance/dependencies and ensuring the projection's
source is the exact verified cache content. A scan originally taken from a
different path is usable only when its complete snapshot matches that same lock;
the recorded original path must still match the approved execution identity.
Check `source` against the verified cache path and the supplied projection digest,
not just its name. Return `None` only after all real verification succeeds;
raise on any denial. Never use a fixture callback to admit a real package.

`projection.run(..., apply=True)` still separately requires a genuine
`authorize_projection` callback. This module supplies neither that permission
nor an activation CLI. Read-only onboarding plans remain plans. Adding the module
does not commission a host adapter or change an existing chat's loaded skills.

## Evidence and limits

Unit tests use temporary synthetic bundles and test-only callbacks. They test
binding/rejection, not scanner truthfulness, host isolation or authority.
Real host qualification must use the operator's unchanged managed scanner,
canonical verifiers and retained evidence, then separately test exact installed
package use. Keep private host paths, settings and receipts out of public source.
One public-example success does not qualify every skill, every scanner release
or native Codex/Claude/Cursor activation. Preserve the host's limits and fail
closed if its required verification or containment is unavailable.

Assisted-by: Briar
