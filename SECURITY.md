# Security and trust boundaries

The CLI reads data, never executes uploaded evidence, and never authorizes
an operation. Use a verifier-owned, non-shared workspace for evidence and
the SQLite archive. Independent pin delivery is outside this repository.
The base fixture uses publicly released demo keys; they are not external
trust roots. Generic exports are integrity checked, not signed, and can
be reconstructed by any party with the data. `origin` and `outcome`
are assertions in a graph, not credentials. Pinning content does not
validate the underlying experiment.

| Threat | What this prototype checks | Residual risk |
| --- | --- | --- |
| Artifact tampering / metadata substitution | Actual bytes, exact digest inventory, typed parent links, record and bundle digest | An unpinned replacement can be internally consistent. |
| Omission | All internal references and payload inventory must close | Whole graph histories, unregistered runs or unknown external records may be omitted. |
| Replay | Identical rows are deduplicated transactionally | Not a global permit replay service; trusted runtime must enforce nonces. |
| Conflicting claims | Both immutable identities survive; no winner is selected | Clients must resolve conflicts under policy. |
| Native signature substitution | Fixed Ed25519 signature and pin checks for the base fixture only | No live trust distribution, revocation or carry-forward for old signer keys. |
| Host compromise / denial | Recovery from a verified portable export is tested | No protection from local administrator, file replacement, unavailable storage or untrusted OpenSSL; bound bundle size is not a multi-tenant resource policy. |

Back up exported bundles and independently delivered pins, separate custody
for each, record exact scope and retain rejected/failed evidence alongside
accepted evidence. Restore into a new file after validating all checksums.
The prototype does not implement deletion, encryption, legal retention,
continuous append-only checkpoints, a public upload service or shared
authorization. Restrict access to reviewed evidence only. For a possible
vulnerability, contact the repository owner privately; do not include keys,
holdouts, raw confidential evidence or exploit details in public issues.
