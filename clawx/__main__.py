"""ClawX CLI: ingest, query, export and verify records without executing payloads."""

import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

from . import adapters as a, registry as r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("verify", "ingest"):
        p = sub.add_parser(command)
        p.add_argument("bundle", type=Path)
        p.add_argument("--expected")
        if command == "ingest":
            p.add_argument("database", type=Path)
    p = sub.add_parser("export")
    p.add_argument("database", type=Path)
    p.add_argument("--subject")
    p = sub.add_parser("artifact")
    p.add_argument("database", type=Path)
    p.add_argument("digest")
    p = sub.add_parser("project-d004")
    p.add_argument("base", type=Path)
    p.add_argument("pins", type=Path)
    p.add_argument("--pin-sha256", required=True)
    args = parser.parse_args()
    try:
        if args.command == "artifact":
            sys.stdout.buffer.write(r.Registry(args.database).artifact(args.digest))
            return 0
        if args.command == "export":
            response = r.Registry(args.database).export(subject=args.subject)
        elif args.command == "project-d004":
            response = a.project_d004(args.base, args.pins, args.pin_sha256)
            r.validate(response)
        else:
            package = r.parse(a.read(args.bundle))
            if args.command == "ingest":
                r.Registry(args.database).ingest(package, expected=args.expected)
            else:
                r.validate(package, args.expected)
            response = {"verification": "structural-integrity", "sha256": package["sha256"],
                        "evidence_maturity": "externally-pinned-bytes" if args.expected else "self-consistent-bytes",
                        "records": len(package["records"]), "independent_result_validation": False}
        sys.stdout.buffer.write(r.canonical(response) + b"\n")
        return 0
    except (ValueError, KeyError, TypeError, OSError, OverflowError, RecursionError,
            sqlite3.Error, subprocess.SubprocessError) as exc:
        print(json.dumps({"verification": "rejected", "reason": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
