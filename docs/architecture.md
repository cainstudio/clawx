# Architecture, contracts and integration

CAIN-42 governs proposal and authorization decisions. MCPGate enforces
permits and emits native receipts. An evaluator under separate custody
checks outcomes; PROOFLOOP packages criteria, observations and verification.
ClawX stores typed references and bytes, not a competing authorization or
experiment ledger. RSI-X consumes a governed accepted/rejected generation
view. FIRME AI maintains public claims, limitations and conformance.

The [wire schema](../schemas/evidence-bundle.schema.json) defines ten v1
record families: proposal, authorization, permit, execution receipt,
experiment, evaluation, provenance, verification, rejection and generation.
Each record has one attached byte object, one subject, an origin label,
an outcome and named references to other records. SHA-256 of canonical
JSON identifies its body; SHA-256 identifies original attachment bytes.
JSON encoding is ASCII, sorted object keys and compact separators; base64
must be canonical. Wire fields use ASCII subject identifiers. Duplicate JSON
members, unknown fields and versions, malformed or ambiguous links, missing
bytes or ancestors, and any digest mismatch cause rejection. Schema syntax
does not replace runtime digest or graph validation.

| Interface | Implemented local behavior |
| --- | --- |
| `project-d004 BASE PINS --pin-sha256 DIGEST` | Projects signed public base fixture bytes. Native permit and receipts remain unmodified. Checks four signatures, the manifest and fixed-operation/request/result/receipt references. The PROOFLOOP projection remains inconclusive because it is not independently signed evaluation. This adapter is specific to that fixture and not a replacement for the full predecessor verifier. |
| `verify FILE [--expected DIGEST]` | Offline check of schema, digest, graph closure and optional bundle pin; reports integrity only. |
| `ingest FILE DATABASE [--expected DIGEST]` | Validates before transaction; identical records deduplicate. Contradictory outcomes preserve their distinct content IDs. Invalid writes roll back. |
| `export DATABASE [--subject ID]` | Returns complete selected subjects with their recursive dependencies, not unrelated siblings. For backup use a full export. |
| `artifact DATABASE DIGEST` | Reads original bytes and rechecks their SHA-256; no MIME interpretation. |

Maximum wire size 8 MiB with up to 512 records and attachments each.
Record order is by content ID, not chronology; generation `parent` and
`supersedes` link ancestors, and a rollback is an appended record rather
than destructive deletion. Integrity checks return nonzero on malformed
or missing evidence. Verification does not change accepted results on
replay; idempotence is local to the same database.

RSI-X integration currently ends at the contract and synthetic lineage
tests. A live generation producer would export a proposal, experiment,
negative attempts, frozen evaluation and accepted/rejected lineage under
an enforced permit. No candidate was run. There is no network API or SDK
release; the JSON/CLI are the developer interfaces. A future read-only API
should enforce tenant identity, store scope-specific durable snapshots and
return only allowlisted summaries, without serving raw bytes by default.

The D004 base bytes are from the [previously published archive](https://github.com/cainstudio/cain-42-public-evidence/tree/ae943e11b104888554714cc51a96fee5e1ddfad7/evidence/2027-01-01-directive-004).
`examples/d004/SHA256SUMS` preserves exact SHA-256 origins. A full D004
verification and its limitations remain documented in that archive.

## GRSI-1.0 draft

The [machine-readable criteria](../standards/GRSI-1.0.json) define C0–C7.
Every compliant deployment must document role identities and custody,
versioned intent, signed policy and permit constraints, allowlisted
execution and replay handling, independent frozen evaluation, content
inventory, lineage, separate trust distribution with rotation/revocation,
matched-compute statistics, preserved failures and rollback, and a
reproduction record. A self-reported signing time does not establish
historical validity after revocation. Require independently received
checkpoint time and explicitly published key-cutoff policy.

The public tests exercise local selected C0–C4 and C6 controls. C5/C7
independence, external adoption and certification are not established.
GRSI draft levels are not the CAIN-42 execution-evidence levels.
