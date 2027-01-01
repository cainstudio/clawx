# Directive 007 engineering report — 2027-01-01

## Verified starting point

The 14 Directive 006 default branch heads and README digests matched
the previous remote records before work began. No equivalent ClawX
product repository appeared in the owned GitHub inventory. The private
websites repository is a static snapshot, not implementation.

The predecessor pins were resolved read-only. Dirty worktrees were not
cleaned, reset or reused for engineering.

| Historical scope | Source commit | Observed predecessor state |
| --- | --- | --- |
| D230 | `fd016d5698b36ad704d6a4d5c28e931590156621` | `d230/unified-architecture`, clean |
| D231-P1 | `1781509c3dc78ac76810492955af0464a261575a` | In the D231 worktree's history |
| D231-P2 | `5aaa4e5ad47f6c7895ed6d6f9ba5941254af15db` | In the D231 worktree's history |
| D231-P3 | `8d2ac94bc11417f5c8a9e4605ae65376d94cbc7a` | `d231/autonomous-discovery`, 31 status entries |
| D233 | `3ada0b5226759157e598e28e45936e302dccd291` | `d233/deductive-algorithmic-synthesis`, 64 status entries |
| D004 | `96177ec2646212a0086517a0f6e4e6da0907088a` | `master-001/directive-004-independent-trust`, clean |
| D005, source seal | `496036fe06841e425b0c22d835351b7795b93f88` | `directive-005/independent-cross-host-trust`, clean |

Engineering used a new `clawx` workspace on `main`. The public manifest
covers all committed release files except itself. No restricted engines,
holdouts, D003 held publication material, private keys or customer data
are part of the prototype. No candidate was run.

## Work registry

| Track | Owner | Dependency and outcome |
| --- | --- | --- |
| Registry / contracts / draft conformance | ClawX engineering | Uses the public D004 base fixture. Local tests and native signature tests passed. |
| Research / claims | FIRME AI research | Uses D006's reconciled frozen evidence; drafts only, no enrollment. |
| Live witness / evaluator | Independent infrastructure operators (not provisioned) | Needs approved hosts and separately delivered trust; blocked. |
| Candidate authorization | CAIN-42 owner and independent gate operators | Needs D6, D7-R1 and D8 resolved; blocked. |

## Acceptance

| ID | Status | Evidence and scope |
| --- | --- | --- |
| D007-01 | PASS | Six-pillar map, relevant project inventory, 14 README/HEAD comparisons. |
| D007-02 | PASS | Pinned histories resolved and untouched; new repository initialized separately. |
| D007-03 | See GitHub ref verification | ClawX is a new dedicated product repository. |
| D007-04 | PASS | Local typed registry, byte checks, retries, retrieval and recovery tested. |
| D007-05 | PASS | Closure, type and subject checks, parent/supersession and conflict retention tested. |
| D007-06 | PASS | Offline pin verification, native fixture signatures and export/import tests. |
| D007-07 | See GitHub ref verification | `SECURITY.md` threat model is included in the release. |
| D007-08 | PASS | Ten versioned record-family definitions checked against the runtime contract. |
| D007-09 | PARTIAL | CAIN-42 authorization/provenance **fixture ingestion** tested; no live control plane. |
| D007-10 | PARTIAL | Original MCPGate permit/receipt artifacts and signatures tested; no deployed connector. |
| D007-11 | PARTIAL | PROOFLOOP-style artifact bindings tested; no independent evaluator or live integration. |
| D007-12 | PASS | RSI-X proposal/experiment/lineage contract and synthetic acceptance/rejection. |
| D007-13 | PASS | D6 reassessed; approved source and qualified host remain **blocked**. |
| D007-14 | PASS | D7-R1 frozen recovery finding reviewed; missing coverage/independent verification remains **blocked**. |
| D007-15 | PASS | D8 frozen scientific verdict reviewed; campaign and execution remain **blocked**. |
| D007-16 | PASS | Public GRSI-1.0 draft and local conformance suite, no adoption or certification. |
| D007-17 | PASS | Separate evaluator/control boundaries specified, not provisioned. |
| D007-18 | PASS | Custody, network, key delivery and checkpoint requirements documented; live run **blocked**. |
| D007-19 | PARTIAL | Matched-compute protocol recorded; no signed enrollment, external evaluator, frozen trials or power plan finalized. |
| D007-20 | PASS | Machine-readable dated primary-source registry; author claims separated from independent evidence. |
| D007-21 | PASS | Product, installation, maturity, evaluator and pricing hypotheses published as design. |
| D007-22 | See GitHub ref verification | Only materially affected product and institutional READMEs need new notes. |
| D007-23 | See GitHub ref verification | No publication claim depends on local files alone. |
| D007-24 | PASS | Six versioned institutional JSON registries, exact-cover release SHA-256. |
| D007-25 | PASS | Engineering report and recommended next steps committed with implementation. |

Validation command: `unshare --net -- python3 -B -m unittest discover -s tests -v`
(17 tests). The first test run revealed an overly broad export expectation;
subject export intentionally includes ancestor closure, not all unrelated
records of ancestor subjects. The final recovery case checks that
distinction. Deployment blockers, scientific design and next milestones
are in [the program record](program.md).
