"""Strict, content-addressed evidence bundles and transactional local storage."""

import base64
import hashlib
import json
import re
import sqlite3
from contextlib import closing

LIMIT = 8 * 1024 * 1024
SCHEMA = "clawx.bundle.v1"
KINDS = {
    "proposal": (), "authorization": ("proposal",), "permit": ("authorization",),
    "execution_receipt": ("permit",), "experiment": ("proposal",),
    "evaluation": ("execution_receipt", "experiment"), "provenance": ("execution_receipt",),
    "verification": ("evaluation",), "rejection": ("proposal",),
    "generation": ("evaluation",),
}
OPTIONAL = {"generation": ("parent", "supersedes")}
NATIVE = {
    "proposal": "cain42", "authorization": "cain42", "permit": "mcpgate",
    "execution_receipt": "mcpgate", "experiment": "rsix", "evaluation": "proofloop",
    "provenance": "clawx", "verification": "proofloop", "rejection": "cain42", "generation": "rsix",
}
DIGEST = re.compile("[0-9a-f]{64}")
TOKEN = re.compile("[A-Za-z0-9][A-Za-z0-9._:-]{0,95}")
OUTCOME = {
    "proposal": ("recorded",), "authorization": ("allow", "deny"), "permit": ("issued",),
    "execution_receipt": ("completed", "failed"), "experiment": ("registered", "failed"),
    "evaluation": ("pass", "fail", "inconclusive"), "provenance": ("recorded",),
    "verification": ("pass", "fail"), "rejection": ("rejected",),
    "generation": ("accepted", "rejected", "rolled-back"),
}


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def unique(pairs):
    out = dict(pairs)
    require(len(out) == len(pairs), "duplicate JSON member")
    return out


def parse(raw):
    require(len(raw) <= LIMIT, "input too large")
    return json.loads(raw, object_pairs_hook=unique)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(value):
    return sha(canonical(value))


def match(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def fields(obj, keys):
    require(type(obj) is dict and obj.keys() == set(keys), "invalid object fields")


def decode(text):
    require(type(text) is str, "artifact must use canonical base64")
    raw = base64.b64decode(text, validate=True)
    require(base64.b64encode(raw).decode() == text, "noncanonical base64")
    return raw


def record(kind, subject, outcome, artifact, **links):
    body = {"schema": f"clawx.{kind}.v1", "kind": kind, "origin": NATIVE[kind],
            "subject": subject, "outcome": outcome, "artifact": artifact, "links": links}
    return {"id": digest(body), "body": body}


def bundle(rows, artifacts):
    entries = {sha(raw): base64.b64encode(raw).decode() for raw in artifacts}
    data = {"schema": SCHEMA, "records": sorted(rows, key=lambda row: row["id"]), "artifacts": entries}
    return {**data, "sha256": digest(data)}


def relation(subject, row, parent, role):
    kind = parent["kind"]
    require(kind == ("generation" if role in ("parent", "supersedes") else role),
            f"wrong link type: {role}")
    if role not in ("parent", "supersedes"):
        require(parent["subject"] == subject, f"wrong link subject: {role}")
    if role == "authorization":
        require(parent["outcome"] == "allow", "denied authorization cannot have a permit")
    if role == "evaluation" and row["kind"] == "generation" and row["outcome"] == "accepted":
        require(parent["outcome"] == "pass", "accepted generation requires a passing evaluation")


def validate(package, expected=None):
    fields(package, ("schema", "records", "artifacts", "sha256"))
    require(package["schema"] == SCHEMA, "unsupported bundle version")
    require(len(canonical(package)) <= LIMIT, "input too large")
    picks = package["records"]
    encoded = package["artifacts"]
    require(type(picks) is list and 0 < len(picks) <= 512 and type(encoded) is dict
            and 0 < len(encoded) <= 512, "invalid bundle inventory")
    manifest = digest({key: value for key, value in package.items() if key != "sha256"})
    require(package["sha256"] == manifest, "bundle digest mismatch")
    require(expected is None or expected == manifest, "independent bundle pin mismatch")
    blobs = {}
    for key, value in encoded.items():
        raw = decode(value)
        require(match(DIGEST, key) and sha(raw) == key, "artifact content hash mismatch")
        blobs[key] = raw
    records = {}
    used = set()
    for row in picks:
        fields(row, ("id", "body"))
        body = row["body"]
        fields(body, ("schema", "kind", "origin", "subject", "outcome", "artifact", "links"))
        k = body["kind"]
        require(type(k) is str and k in KINDS and body["schema"] == f"clawx.{k}.v1"
                and body["origin"] == NATIVE[k], "unsupported record contract")
        require(match(TOKEN, body["subject"]) and body["outcome"] in OUTCOME[k]
                and match(DIGEST, body["artifact"]) and body["artifact"] in blobs, "invalid record or missing artifact")
        key = row["id"]
        require(key == digest(body) and key not in records, "record digest mismatch or duplicate record")
        links = body["links"]
        require(type(links) is dict and set(KINDS[k]) <= links.keys() <= set(KINDS[k] + OPTIONAL.get(k, ()))
                and all(match(DIGEST, x) for x in links.values()), "invalid provenance links")
        require(set(links) != {"evaluation", "parent", "supersedes"}
                or links["parent"] != links["supersedes"], "ambiguous generation links")
        records[key] = body
        used.add(body["artifact"])
    require(list(records) == sorted(records), "noncanonical record order")
    require(used == blobs.keys(), "unreferenced artifact")
    pending, visited = set(), set()

    def walk(key):
        require(key not in pending, "cyclic provenance")
        if key in visited:
            return
        pending.add(key)
        row = records[key]
        for role, target in row["links"].items():
            require(target in records, "missing provenance record")
            relation(row["subject"], row, records[target], role)
            walk(target)
        if row["kind"] == "evaluation":
            receipt = records[row["links"]["execution_receipt"]]
            auth = records[records[receipt["links"]["permit"]]["links"]["authorization"]]
            exp = records[row["links"]["experiment"]]
            require(exp["links"]["proposal"] == auth["links"]["proposal"], "evaluation crosses proposal lineages")
        pending.remove(key)
        visited.add(key)

    for key in records:
        walk(key)
    return records, blobs


class Registry:
    def __init__(self, path):
        self.path = path

    def ingest(self, package, *, expected=None):
        rows, blobs = validate(package, expected)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, body BLOB NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS blobs (id TEXT PRIMARY KEY, raw BLOB NOT NULL)")
            db.execute("BEGIN IMMEDIATE")
            for table, items in (("records", {key: canonical(body) for key, body in rows.items()}),
                                 ("blobs", blobs)):
                col = {"records": "body", "blobs": "raw"}[table]
                for key, value in items.items():
                    db.execute(f"INSERT OR IGNORE INTO {table} VALUES (?, ?)", (key, value))
                    require(db.execute(f"SELECT {col} FROM {table} WHERE id=?", (key,)).fetchone()[0] == value,
                            "stored content conflicts with its address")
        return package["sha256"]

    def _open(self):
        from pathlib import Path

        return sqlite3.connect(Path(self.path).resolve().as_uri() + "?mode=ro", uri=True)

    def artifact(self, key):
        require(match(DIGEST, key), "invalid artifact digest")
        with closing(self._open()) as db:
            row = db.execute("SELECT raw FROM blobs WHERE id=?", (key,)).fetchone()
        require(row is not None and sha(row[0]) == key, "missing or corrupted stored artifact")
        return row[0]

    def export(self, *, subject=None):
        with closing(self._open()) as db:
            db.execute("BEGIN")
            count = db.execute("SELECT COUNT(*) FROM records").fetchone()[0]
            require(0 < count <= 512, "local registry export limit exceeded or registry empty")
            inventory = {}
            for key, raw in db.execute("SELECT id, body FROM records"):
                value = parse(raw)
                require(key == digest(value), "corrupted stored record")
                inventory[key] = value
            selected = {key for key, body in inventory.items() if subject is None or body["subject"] == subject}
            pending = list(selected)
            while pending:
                for target in inventory[pending.pop()]["links"].values():
                    require(target in inventory, "missing stored provenance record")
                    if target not in selected:
                        pending.append(target)
                        selected.add(target)
            artifacts = {inventory[key]["artifact"] for key in selected}
            blobs = []
            total = 0
            for key in artifacts:
                row = db.execute("SELECT raw FROM blobs WHERE id=?", (key,)).fetchone()
                require(row is not None and sha(row[0]) == key, "missing or corrupted stored artifact")
                total += len(row[0])
                require(total <= LIMIT, "local registry export too large")
                blobs.append(row[0])
        output = bundle([{"id": key, "body": inventory[key]} for key in selected], blobs)
        validate(output)
        return output
