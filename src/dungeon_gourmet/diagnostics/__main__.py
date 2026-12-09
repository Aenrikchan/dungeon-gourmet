"""Freeze, run, audit and report a bounded diagnostic pilot."""

import argparse
import getpass
import json
import os
from pathlib import Path

from .config import DiagnosticConfig
from .report import report
from .study import audit, freeze, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    freezing = commands.add_parser("freeze")
    freezing.add_argument("--config", type=Path, required=True)
    freezing.add_argument("--output", type=Path, required=True)
    for name in ("run", "collect", "evaluate"):
        command = commands.add_parser(name)
        command.add_argument("--protocol", type=Path, required=True)
        command.add_argument("--study-dir", type=Path, required=True)
        command.add_argument("--adapter", choices=("mock", "luna"), required=True)
        command.add_argument("--max-cost-usd", type=float)
        command.add_argument("--key-stdin", action="store_true")
    auditing = commands.add_parser("audit")
    auditing.add_argument("--protocol", type=Path, required=True)
    auditing.add_argument("--study-dir", type=Path, required=True)
    reporting = commands.add_parser("report")
    reporting.add_argument("--study-dir", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "freeze":
        cfg = DiagnosticConfig.model_validate_json(
            args.config.read_text(encoding="utf-8")
        )
        result = freeze(args.output, cfg)
        print(
            json.dumps(
                {"hash": result["hash"], "protocol": str(args.output / "protocol.json")}
            )
        )
    elif args.command == "audit":
        result = audit(args.protocol, args.study_dir)
        print(json.dumps(result, indent=2))
        return 0 if result["ok"] else 2
    elif args.command == "report":
        result = report(args.study_dir)
        print(
            json.dumps(
                {
                    "complete": result["complete"],
                    "report": str(args.study_dir / "report.md"),
                }
            )
        )
    else:
        key = None
        if args.adapter == "luna":
            if args.max_cost_usd is None or args.max_cost_usd <= 0:
                parser.error("Live diagnostics require an explicit positive USD cap")
            key = (
                getpass.getpass("API key (not stored): ")
                if args.key_stdin
                else os.environ.get("OPENAI_API_KEY")
            )
            if not key:
                parser.error("Supply a process key or --key-stdin")
        run(
            args.protocol,
            args.study_dir,
            args.adapter,
            args.max_cost_usd,
            key,
            phase="all" if args.command == "run" else args.command,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
