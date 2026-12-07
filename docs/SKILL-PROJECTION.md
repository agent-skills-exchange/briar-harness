# Optional shared-skill projection

agent_skills_exchange.projection extracts the first-party installed projector:
manifest/source-path validation, canonical tree/name checks, managed-host collision
detection, projection comparison, missing-link creation and atomic preservation/
update of verified legacy aliases. It is an optional stdlib module, not imported
by core startup, a CLI installer or a separate maintained scanner. No host paths,
private registry, optional-skill list or secret is bundled. No installed caller
or active-chat exposure changes by importing this source.

run(manifest_path, apply=False) checks without writes. The manifest explicitly
supplies canonical_root, projection_root, managed_cursor_root, skills and relevant
runtime exclusions/overrides. Schema1 may use an explicitly supplied
legacy_managed_root; it no longer guesses a home-directory path. Absolute/relative
host roots remain operator-selected trust boundaries, not automatic confinement.
Renamed frontmatter/managed-host overrides are metadata, not signed permission.

run(..., apply=True, inspect_source=..., authorize_projection=...) requires both
callbacks. inspect_source(source, digest) must perform genuine pinned-package
provenance/dependency and complete static inspection under host policy, including
the existing core intake checks where core-managed. No optional scan-after-write
shortcut or fallback executable is retained. authorize_projection(binding) must
verify actual scoped workload identity/permission; binding includes canonical
source/digest, destination/state and legacy symlink preimages. Each must raise on
denial, return None only on success. Boolean/string returns fail. A no-op callback
is NOT a verifier; synthetic test callbacks are not suitable for real activation.
Missing/failed/incomplete inspection must deny. No YubiKey/GUI/credential policy
is implemented by this module; hosts commission their supported verification.

Source contents are rechecked after callbacks and before creation/update. Existing
real/divergent/unrelated destinations are preserved, not deleted or overwritten.
Legacy replacement uses a temporary symlink and atomic replacement after checking
its preimage. Missing legacy names are not newly created. The operation is not a
multi-skill transaction: an earlier verified link can remain if a later item fails.
Source/destination parent races and mutable post-activation source are not solved
by these checks; enforce filesystem custody separately. Private/internal helpers
are not an isolation boundary against arbitrary Python execution.

Legacy tree_digest identifies projection content, not a signed package, complete
filesystem metadata or authorization: it excludes .git/__pycache__/.pyc and does
not hash modes. The real inspector must independently bind its complete exact
package/manifest/scanner/policy identities and reject disallowed runtime files;
do not use this content digest to waive core inspection or package admission.
Private host wrappers retain real scanner/verifier integration. Later migration
stages still own their installation, actual compatibility and caller switch.

For a current managed-host evidence path, see [managed inspection](MANAGED-INSPECTION.md).
The optional reader binds exact package bytes to the host's final SkillSpector
2.13.9 evidence using independently provisioned canonical host verifiers. It does
not route the managed wrapper through the legacy raw-scanner command, replace
host containment, or supply projection permission. Real host qualification and
operator-provided expected identities remain required.

Qualification:36 original synthetic regressions and9 new gate tests,220 integrated
tests locally on Python3.14.4/jsonschema4.19.2, no skips. Host registry/index/private
business-source tests remain private, not copied or silently waived. New tests
prove callback ordering/denial/redaction/source-drift and absent implicit defaults
using temporary fixtures only. No actual skill installation, scanner invocation,
service/provider/model/credential operation or native host reload was performed.
Actual protected Python3.12/3.14 CI and fresh remote recovery remain required.
