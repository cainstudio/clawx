"""GRSI draft local conformance tests; not certification or independent assessment."""

import json
import unittest
from pathlib import Path

from clawx import adapters as a, registry as r
from test_registry import FIXTURE, PIN, graph


class DraftConformance(unittest.TestCase):
    def test_c0_c4_exact_bytes_and_versioned_graph(self):
        rows, raw = graph()
        package = r.bundle(rows.values(), raw)
        unpacked, data = r.validate(r.parse(r.canonical(package)), expected=package["sha256"])
        self.assertEqual(len(unpacked), 10)
        self.assertEqual(set(data.values()), set(raw))

    def test_c1_c2_locally_signed_fixture_only(self):
        package = a.project_d004(FIXTURE / "base", FIXTURE / "trust.json", PIN)
        unpacked, _ = r.validate(package)
        self.assertIn("issued", {x["outcome"] for x in unpacked.values() if x["kind"] == "permit"})
        self.assertEqual({x["outcome"] for x in unpacked.values() if x["kind"] == "evaluation"}, {"inconclusive"})

    def test_c3_c6_failed_evaluation_never_accepts_generation(self):
        rows, raw = graph(evaluation="fail")
        r.validate(r.bundle(rows.values(), raw))
        generation = rows["generation"]["body"]
        rows["generation"] = r.record("generation", generation["subject"], "accepted",
                                      generation["artifact"], **generation["links"])
        with self.assertRaisesRegex(r.Invalid, "requires a passing evaluation"):
            r.validate(r.bundle(rows.values(), raw))

    def test_draft_does_not_claim_certification(self):
        file = Path(__file__).resolve().parents[1] / "standards/GRSI-1.0.json"
        spec = json.loads(file.read_bytes())
        self.assertEqual(spec["status"], "draft")
        self.assertEqual(set(spec["criteria"]), {f"C{i}" for i in range(8)})
