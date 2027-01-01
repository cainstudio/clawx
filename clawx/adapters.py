"""Interpret one exact predecessor fixture; preserve the original signed bytes."""

import os
import stat
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from . import registry as r

FILES = ("clawx", "decision", "manifest", "permit", "proofloop", "receipt", "request", "result")


def read(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        r.require(stat.S_ISREG(info.st_mode), "input is not a regular file")
        raw = stream.read(r.LIMIT + 1)
    r.require(len(raw) == info.st_size <= r.LIMIT, "input size changed or exceeds limit")
    return raw


def open_native(envelope, pem):
    r.fields(envelope, ("body", "signature"))
    raw, sig = (r.decode(envelope[k]) for k in ("body", "signature"))
    der = pem.removeprefix("-----BEGIN PUBLIC KEY-----\n").removesuffix("\n-----END PUBLIC KEY-----\n")
    public = r.decode(der)
    r.require(len(public) == 44 and public.startswith(bytes.fromhex("302a300506032b6570032100"))
              and len(sig) == 64, "expected canonical Ed25519 trust and signature")
    with TemporaryDirectory(prefix="clawx-verify-") as tmp:
        key, body, signature = paths = [Path(tmp) / n for n in ("key.der", "body", "sig")]
        for path, data in zip(paths, (public, raw, sig)):
            path.write_bytes(data)
        result = subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-keyform", "DER",
                                 "-inkey", key, "-rawin", "-in", body, "-sigfile", signature],
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
        r.require(result.returncode == 0, "native signature rejected")
    decoded = r.parse(raw)
    r.require(r.canonical(decoded) == raw, "noncanonical signed body")
    return decoded


def project_d004(directory, pins, expected_pin):
    """Check the D004 base fixture's signatures and bindings, not full witness/evaluation custody."""
    raw_pins = read(pins)
    r.require(r.sha(raw_pins) == expected_pin, "public trust pin mismatch")
    trust = r.parse(raw_pins)["witness"]["phase1"]
    payloads = {name: read(directory / (name + ".json")) for name in FILES}
    values = {key: r.parse(raw) for key, raw in payloads.items()}
    executor = trust["executor_pem"]
    authorizer = trust["authorizer_pem"]
    r.require(executor != authorizer, "fixture keys must differ")
    manifest = open_native(values["manifest"], executor)
    receipt = open_native(values["receipt"], executor)
    permit = open_native(values["permit"]["authorization"], authorizer)
    native = open_native(values["permit"]["native"], authorizer)
    r.require(manifest["schema"] == "firme.phase1.bundle.v1"
              and manifest["files"] == {f"{key}.json": {"bytes": len(raw), "sha256": r.sha(raw)}
                                        for key, raw in payloads.items() if key != "manifest"},
              "fixture manifest mismatch")
    request, result = values["request"], values["result"]
    proof, lineage = values["proofloop"], values["clawx"]
    subject = request["id"]
    r.require(request["schema"] == "firme.phase1.request.v1" and request["operation"] == "emit_test_result"
              and result == {"message": "FIRME AI governed execution test"} and request["scope"] == result
              and permit["request_sha256"] == receipt["request_sha256"] == r.sha(payloads["request"])
              and permit["native_sha256"] == r.digest(values["permit"]["native"])
              and native["resource"] == permit["operation"] == receipt["operation"] == request["operation"]
              and native["nonce"] == permit["nonce"] == receipt["nonce"]
              and native["decision"] == values["decision"]["decision"] == "allow"
              and permit["permit_id"] == receipt["permit_id"] and receipt["status"] == "completed"
              and manifest["receipt_id"] == receipt["receipt_id"] == proof["execution_receipt"]
              == lineage["receipt"]
              and receipt["result_sha256"] == proof["result_sha256"] == r.sha(payloads["result"])
              and lineage["content_sha256"] == r.sha(payloads["receipt"])
              and proof["case"] == subject and proof["operation_spec"]["result"] == result
              and permit["issued_at"] <= receipt["started_at"] <= receipt["completed_at"] < permit["expires_at"],
              "fixed fixture lineage, permit, or result mismatch")
    rows = {}

    def add(kind, outcome, artifact, **links):
        rows[kind] = r.record(kind, subject, outcome, r.sha(payloads[artifact]),
                              **{key: rows[target]["id"] for key, target in links.items()})

    add("proposal", "recorded", "request")
    add("authorization", "allow", "decision", proposal="proposal")
    add("permit", "issued", "permit", authorization="authorization")
    add("execution_receipt", "completed", "receipt", permit="permit")
    add("experiment", "registered", "result", proposal="proposal")
    add("evaluation", "inconclusive", "proofloop", experiment="experiment", execution_receipt="execution_receipt")
    add("provenance", "recorded", "clawx", execution_receipt="execution_receipt")
    add("verification", "pass", "manifest", evaluation="evaluation")
    return r.bundle(rows.values(), payloads.values())
