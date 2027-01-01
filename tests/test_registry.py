import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from clawx import adapters as a, contracts, registry as r

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples/d004"
PIN = "426959a89811854f60a950cbd39762f1407623ea490fb9673ac66ef306c9dadb"


def graph(subject="trial", evaluation="pass", parent=None, supersedes=None):
    rows = {}
    artifacts = []

    def add(kind, outcome, **links):
        raw = r.canonical({"fixture": subject, "kind": kind, "reported": outcome})
        artifacts.append(raw)
        rows[kind] = r.record(kind, subject, outcome, r.sha(raw), **links)
        return rows[kind]["id"]

    proposal = add("proposal", "recorded")
    auth = add("authorization", "allow", proposal=proposal)
    permit = add("permit", "issued", authorization=auth)
    receipt = add("execution_receipt", "completed" if evaluation == "pass" else "failed", permit=permit)
    experiment = add("experiment", "registered" if evaluation == "pass" else "failed", proposal=proposal)
    evaluated = add("evaluation", evaluation, experiment=experiment, execution_receipt=receipt)
    add("provenance", "recorded", execution_receipt=receipt)
    add("verification", "pass", evaluation=evaluated)
    add("rejection", "rejected", proposal=proposal)
    lineage = {"evaluation": evaluated}
    if parent:
        lineage["parent"] = parent
    if supersedes:
        lineage["supersedes"] = supersedes
    add("generation", "accepted" if evaluation == "pass" else "rejected", **lineage)
    return rows, artifacts


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.db = r.Registry(self.directory / "archive.sqlite")
        self.rows, self.raw = graph()
        self.data = r.bundle(self.rows.values(), self.raw)

    def test_roundtrip_pinned_retrieval_and_deterministic_replay(self):
        self.db.ingest(self.data, expected=self.data["sha256"])
        self.db.ingest(self.data)
        self.assertEqual(self.db.export(), self.data)
        self.assertEqual(self.db.artifact(r.sha(self.raw[0])), self.raw[0])
        with self.assertRaisesRegex(r.Invalid, "independent bundle pin"):
            r.validate(self.data, "0" * 64)

    def test_conflicting_evaluations_and_rejection_preserved(self):
        other, raw = graph(evaluation="fail")
        self.db.ingest(self.data)
        self.db.ingest(r.bundle(other.values(), raw))
        records, _ = r.validate(self.db.export(subject="trial"))
        self.assertEqual({v["outcome"] for v in records.values() if v["kind"] == "evaluation"},
                         {"pass", "fail"})
        self.assertEqual({v["outcome"] for v in records.values() if v["kind"] == "generation"},
                         {"accepted", "rejected"})

    def test_generation_export_closure_and_recovery(self):
        second, raw = graph("second", parent=self.rows["generation"]["id"])
        third, raw3 = graph("third", parent=self.rows["generation"]["id"], supersedes=second["generation"]["id"])
        values = [*self.rows.values(), *second.values(), *third.values()]
        self.db.ingest(r.bundle(values, [*self.raw, *raw, *raw3]))
        exported = self.db.export(subject="third")
        restored = r.Registry(self.directory / "restored.sqlite")
        restored.ingest(exported, expected=exported["sha256"])
        self.assertEqual(restored.export(), exported)
        exported_ids = {row["id"] for row in exported["records"]}
        self.assertTrue({second["generation"]["id"], self.rows["generation"]["id"]} <= exported_ids)
        self.assertNotIn(second["rejection"]["id"], exported_ids)
        self.assertEqual(len(self.db.export()["records"]), 30)

    def test_missing_relationship_and_artifact(self):
        rows = [row for name, row in self.rows.items() if name != "authorization"]
        with self.assertRaisesRegex(r.Invalid, "missing provenance"):
            r.validate(r.bundle(rows, [raw for raw in self.raw if r.sha(raw) != self.rows["authorization"]["body"]["artifact"]]))
        with self.assertRaisesRegex(r.Invalid, "missing artifact"):
            r.validate(r.bundle(self.rows.values(), self.raw[:-1]))

    def test_tampered_bytes_even_with_refreshed_manifest(self):
        self.data["artifacts"][r.sha(self.raw[0])] = r.bundle([], [b"changed"])["artifacts"][r.sha(b"changed")]
        unsigned = {key: value for key, value in self.data.items() if key != "sha256"}
        self.data["sha256"] = r.digest(unsigned)
        with self.assertRaisesRegex(r.Invalid, "artifact content hash"):
            r.validate(self.data)

    def test_denied_permit_fails(self):
        proposal = self.rows["proposal"]
        authorization = r.record("authorization", "trial", "deny", r.sha(self.raw[1]), proposal=proposal["id"])
        permit = r.record("permit", "trial", "issued", r.sha(self.raw[2]), authorization=authorization["id"])
        with self.assertRaisesRegex(r.Invalid, "denied authorization"):
            r.validate(r.bundle([proposal, authorization, permit], self.raw[:3]))

    def test_cross_subject_evidence_rejected(self):
        proposal = self.rows["proposal"]
        wrong = r.record("authorization", "unrelated", "allow", r.sha(self.raw[1]), proposal=proposal["id"])
        with self.assertRaisesRegex(r.Invalid, "wrong link subject"):
            r.validate(r.bundle([proposal, wrong], self.raw[:2]))

    def test_invalid_versions_and_duplicate_members(self):
        self.data["schema"] = "clawx.bundle.v2"
        with self.assertRaisesRegex(r.Invalid, "unsupported bundle version"):
            r.validate(self.data)
        with self.assertRaisesRegex(r.Invalid, "duplicate JSON member"):
            r.parse(b'{"schema":1,"schema":2}')
        with self.assertRaisesRegex(r.Invalid, "duplicate record"):
            r.validate(r.bundle([*self.rows.values(), self.rows["proposal"]], self.raw))

    def test_stored_tamper_detected(self):
        self.db.ingest(self.data)
        with sqlite3.connect(self.db.path) as connection:
            connection.execute("UPDATE blobs SET raw=? WHERE id=?", (b"damaged", r.sha(self.raw[0])))
        with self.assertRaisesRegex(r.Invalid, "corrupted stored artifact"):
            self.db.export()
        with self.assertRaisesRegex(r.Invalid, "corrupted stored artifact"):
            self.db.artifact(r.sha(self.raw[0]))

    def test_d004_native_signature_and_projection(self):
        projected = a.project_d004(FIXTURE / "base", FIXTURE / "trust.json", PIN)
        rows, _ = r.validate(projected)
        self.assertEqual(len(rows), 8)
        self.assertEqual(next(x["outcome"] for x in rows.values() if x["kind"] == "evaluation"), "inconclusive")
        self.db.ingest(projected)
        self.assertEqual(self.db.export(), projected)

    def test_d004_native_wrong_pin_or_signature(self):
        with self.assertRaisesRegex(r.Invalid, "trust pin mismatch"):
            a.project_d004(FIXTURE / "base", FIXTURE / "trust.json", "0" * 64)
        original = r.parse((FIXTURE / "base/receipt.json").read_bytes())
        trust = r.parse((FIXTURE / "trust.json").read_bytes())
        with self.assertRaisesRegex(r.Invalid, "signature rejected"):
            a.open_native(original, trust["witness"]["phase1"]["authorizer_pem"])

    def test_wire_schema_covers_all_ten_contracts(self):
        schema = json.loads((ROOT / "schemas/evidence-bundle.schema.json").read_bytes())
        self.assertEqual(schema, contracts.schema())
        self.assertEqual({row["body"]["schema"] for row in self.rows.values()},
                         {f"clawx.{kind}.v1" for kind in schema["$defs"]})

    def test_cli_valid_and_nonzero_on_missing_evidence(self):
        package = self.directory / "sample.json"
        package.write_bytes(r.canonical(self.data))
        command = [sys.executable, "-B", "-m", "clawx", "verify", str(package)]
        good = subprocess.run(command, check=True, capture_output=True)
        self.assertFalse(r.parse(good.stdout)["independent_result_validation"])
        package.write_bytes(b"{}")
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)
