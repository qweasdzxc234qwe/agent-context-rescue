from __future__ import annotations

import argparse
import json
from pathlib import Path

from .core import backup, doctor, recovery_plan, report, support_report, verify


def main() -> int:
    parser = argparse.ArgumentParser(description="Recover and protect AI coding workspace context.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("scan", "backup", "doctor", "support"):
        command = commands.add_parser(name)
        command.add_argument("--root", type=Path, required=True)
        command.add_argument("--output", type=Path, required=True)
    plan = commands.add_parser("plan")
    plan.add_argument("--root", type=Path, required=True)
    plan.add_argument("--search", type=Path, action="append", required=True)
    plan.add_argument("--output", type=Path, required=True)
    check = commands.add_parser("verify")
    check.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "scan":
        args.output.write_text(json.dumps(report(args.root), indent=2), encoding="utf-8")
        print(f"Wrote {args.output}")
    elif args.command == "doctor":
        diagnosis = doctor(args.root)
        args.output.write_text(json.dumps(diagnosis, indent=2), encoding="utf-8")
        print(f"Health: {diagnosis['status']}; wrote {args.output}")
    elif args.command == "support":
        args.output.write_text(json.dumps(support_report(args.root), indent=2), encoding="utf-8")
        print(f"Wrote privacy-safe report {args.output}")
    elif args.command == "plan":
        args.output.write_text(json.dumps(recovery_plan(args.root, args.search), indent=2), encoding="utf-8")
        print(f"Wrote recovery plan {args.output}")
    elif args.command == "backup":
        manifest = backup(args.root, args.output)
        print(f"Backed up {len(manifest['files'])} files to {args.output}")
    else:
        valid, message = verify(args.archive)
        print(message)
        return 0 if valid else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())