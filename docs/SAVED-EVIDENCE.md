# Saved-evidence reduction and local reuse

Optional stdlib modules bounded_evidence, evidence_batch and evidence_limits
preserve the first-party reducers. They are not imported by core startup and do
not run shell commands, producers, network, model or memory-service calls.
Only explicitly selected local files or live stdin are read. Input data and
reported text remain untrusted. Reduction is not sanitization or authority.

The single-source CLI is:

```text
python3 -m agent_skills_exchange.bounded_evidence SOURCE --source-bytes N --output-bytes N --fields EXACT.DOTTED.FIELD ...
```

Use SOURCE=- for stdin; select exactly one mode: --fields, --mail or --lines
FIRST LAST. --json-text EXACT.PATH explicitly decodes a JSON text envelope before
field selection; it never guesses which text is JSON. Zero/null/missing stay
distinct. Mail returns the plain-text reply and headers, omitting recognized
quoted history; no complete quotation detector or privacy scrubber is promised.
Ranges are inclusive and cannot claim lines beyond the saved source.

Choose positive byte bounds from the actual task/host policy. Both saved files
and stdin are acquired with the chosen bound, never silently truncated. Output
measurement includes UTF8 encoding and the final newline. Oversized selected
values return a bounded not_returned notice, not partial evidence; callers must
read availability, not infer successful evidence from process exit0 alone. Input,
parse and invalid-selector failures return2. If a deliberately tiny output bound
cannot contain even an error object, the command returns2 without stdout.

Programmatic json_document/select/unquote/render retain the same mechanisms.
render's historical4096-byte default remains a formatting compatibility default,
not an acquisition quota. CLI operations require explicit output/acquisition
bounds. Strict JSON rejects duplicate keys, NaN/Infinity and exponent overflow,
including an explicitly selected embedded JSON text. No missing value becomes0.

Batch CLI:

```text
python3 -m agent_skills_exchange.evidence_batch PLAN --limits-json LIMITS_OBJECT [--receipt PATH] [--reuse]
```

PLAN supplies named sources with exact fields or inclusive lines, optional
json_text for JSON fields, and optional timezone-aware valid_until_utc. Paths are
relative to the plan or explicit absolute paths. build(plan, limits=EvidenceLimits)
is the same programmatic mechanism. Limits require explicit positive integer
metadata_bytes/source_bytes/batch_bytes/max_sources/max_fields/output_bytes.
No hidden universal source/field/acquisition cap is imported from laptop policy.
Tests explicitly supply the donor bounds as fixture values, not product defaults.

Batch output must fit as a whole; no silent selection truncation or receipt on
oversize. A receipt binds exact plan bytes, complete acquired source hashes,
selected limits, optional deadline and reduced evidence. --reuse recomputes those
local bindings and returns unchanged/evidence_repeated:false only if all match.
Changes outside selected fields/lines still invalidate reuse. Older private
receipts lack explicit limits and must fail reuse rather than being silently
trusted or rewritten. Deliberate rebuilding stays with the caller.

Receipt writes are explicit --receipt operations: owner-only temporary file,
atomic replace, no replacement of plan/source paths or symlinks, and no receipt
larger than its selected metadata/reuse bound. Receipts contain selected evidence
and private paths; store them in private custody. There is no upload, automatic
cleanup, immutable/signed storage claim or built-in execution-authority verifier.
Tool/host permissions still govern reading and writing the exact selected paths.

Scope is LOCAL SNAPSHOTS ONLY. Source hashes, matching receipts and future dates
are neither evidence of remote freshness nor signed authority. Acquired files
can change after reading; a batch is not an atomic multi-source snapshot. Live
freshness, authorized acquisition, source authentication and privacy/redaction
must be established separately. No inferred remote recheck, watcher or retry.
The private memory-search adapter remains separate, with MemPalace review deferred.

Qualification:24 original regressions retained,12 new boundary tests and236
baseline tests (272 integrated), locally Python3.14.4/jsonschema4.19.2, no skips.
Synthetic saved fixtures/subprocess CLIs only; no real communications, memory,
remote service, scanner or installed hook operation. Genuine protected
Python3.12/3.14 CI and fresh remote recovery remain source-delivery gates.
