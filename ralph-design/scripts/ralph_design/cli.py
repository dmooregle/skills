"""Command line for ralph-design mechanical scripts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ralph_design.errors import DesignError
from ralph_design.facts import collect_facts
from ralph_design.security import check_security
from ralph_design.spec import check_spec, write_spec


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    command = _command_from_argv0()
    if command:
        argv = [command, *argv]
    parser = argparse.ArgumentParser(prog="ralph-design")
    sub = parser.add_subparsers(dest="command", required=True)

    facts = sub.add_parser("facts", help="Report workspace facts")
    facts.add_argument("--project", default=".")

    write = sub.add_parser("write", help="Write the confirmed spec")
    write.add_argument("--project", default=".")
    write.add_argument("--from", dest="source", required=True)
    write.add_argument("--path")
    write.add_argument("--confirmed", action="store_true")

    check = sub.add_parser("check", help="Check spec structure")
    check.add_argument("spec")

    security = sub.add_parser("security", help="Check security phrases")
    security.add_argument("spec")

    args = parser.parse_args(argv)
    try:
        if args.command == "facts":
            print(json.dumps(collect_facts(Path(args.project)), indent=2))
            return 0
        if args.command == "write":
            destination = write_spec(
                project=Path(args.project).resolve(),
                source=Path(args.source),
                confirmed=args.confirmed,
                path=Path(args.path) if args.path else None,
            )
            print(destination)
            return 0
        if args.command == "check":
            errors = check_spec(Path(args.spec))
            if errors:
                for item in errors:
                    print(item, file=sys.stderr)
                return 1
            print("ok")
            return 0
        if args.command == "security":
            errors, flags = check_security(Path(args.spec))
            for item in flags:
                print(f"flag: {item}")
            if errors:
                for item in errors:
                    print(item, file=sys.stderr)
                return 1
            print("ok")
            return 0
    except DesignError as error:
        print(str(error), file=sys.stderr)
        return error.code
    return 2


def _command_from_argv0() -> str | None:
    name = Path(sys.argv[0]).name
    mapping = {
        "ralph-design-facts": "facts",
        "ralph-design-write": "write",
        "ralph-design-check": "check",
        "ralph-design-security": "security",
    }
    return mapping.get(name)
