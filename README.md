# ClawX

ClawX is a local evidence registry for governed AI execution and research.
It preserves artifacts by SHA-256 and links proposals, permits, receipts,
evaluations, failures and generations without acquiring permission to execute
anything. It is a tested prototype, not a hosted service or independent
evaluator.

**Implemented:** transactional SQLite ingestion and artifact retrieval,
typed provenance, exact-cover portable export, offline verification,
idempotent re-ingest, preservation of conflicting and rejected records,
and recovery into a fresh database. A fixture adapter checks four native
Ed25519 signatures and the artifact bindings of the public Directive 004
base fixture. It reads CAIN-42/ClawX provenance, MCPGate authorization
and receipt evidence, and the PROOFLOOP-style result projection. It does
not run those products or award an independent result verdict.

## Verify and try it

Python 3.11+, with SQLite (normally included); OpenSSL 3 is required for
the native fixture adapter. No Python packages need installation.

```sh
python3 -B -m unittest discover -s tests -v
sha256sum --strict -c manifests/SHA256SUMS

python3 -B -m clawx project-d004 examples/d004/base examples/d004/trust.json \
  --pin-sha256 426959a89811854f60a950cbd39762f1407623ea490fb9673ac66ef306c9dadb \
  > bundle.json
python3 -B -m clawx verify bundle.json
python3 -B -m clawx ingest bundle.json registry.sqlite
python3 -B -m clawx export registry.sqlite --subject d004-fixed-result > exported.json
python3 -B -m clawx verify exported.json
```

Use `--expected DIGEST` with `verify` and `ingest` when a bundle digest was
delivered through an independently authenticated channel. That option pins
bytes; it does not certify their source or the result.
`python3 -B -m clawx artifact registry.sqlite DIGEST` outputs the verified
artifact bytes. Do not pipe untrusted artifacts to an interpreter. See the
[contract and operating guide](docs/architecture.md), [security model](SECURITY.md),
[GRSI draft](standards/GRSI-1.0.json) and [research/program record](docs/program.md).

CAIN-42 is an AGI research and development platform by FIRME AI CORPORATION.
AGI and sustained second-order RSI are not established. RSI is experimental.
Class E independent scientific replication remains open. Directive 004 and
005 governance evidence remains Level 3, not Level 4; D6, D7-R1 and D8
block new RSI-X candidate execution.

## CAIN-42 evidence provenance

See the [D016–D021 registry example](docs/d016-d021-evidence-registry.md) for digest separation, public projections and preservation of failed gates. ClawX is a prototype, not an independent auditor or production trust service.


## CAIN-42 ecosystem and public evidence

[Three-site evidence archive](https://github.com/cainstudio/cain-42-public-evidence/tree/main/ecosystem). This repository is a local evidence registry prototype. The ecosystem archive separately identifies public site snapshots, exact mirrored files and link-only records.
