"""Command line: run, compare, calibrate.

Exit codes: 0 = fine, 1 = quality gate failed, 2 = EvalGate itself could not run.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from .cache import AnswerCache
from .compare import cohens_kappa, compare
from .judge import judge
from .models import Run, Suite
from .report import html, markdown
from .runner import run_suite


def _write(text: str, path: str | None) -> None:
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(text, encoding="utf-8")


def cmd_run(args: argparse.Namespace) -> int:
    suite = Suite.load(args.suite)
    if args.cache and not args.app_version:
        raise ValueError("--cache needs --app-version, or a changed app would replay old answers")
    if args.replay and not args.cache:
        raise ValueError("--replay needs --cache")
    cache = None
    if args.cache:
        cache = AnswerCache(args.cache, suite.name, args.app_version, args.replay)
    run = run_suite(suite, label=args.label, cache=cache)
    if run.dead:
        # Not a quality drop, and saving it as a baseline would make every later run look fine.
        raise RuntimeError(f"the app failed on every question, so nothing was scored: {run.dead}")
    run.save(args.out)
    result = compare(Run.load(args.baseline), run, suite.gate) if args.baseline else None
    text = markdown(run, result)
    print(text)
    _write(text, args.report)
    if args.html:
        _write(html(run, result), args.html)
    return int(result.failed) if result else 0


def cmd_calibrate(args: argparse.Namespace) -> int:
    """CSV columns: rule, question, answer, human (good or bad)."""
    with open(args.labels, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    human, machine = [], []
    for number, row in enumerate(rows, 2):
        if row["human"] not in ("good", "bad"):
            raise ValueError(f"line {number}: human must be 'good' or 'bad'")
        human.append(row["human"] == "good")
        machine.append(judge(row["rule"], row["question"], row["answer"])[0])
        if human[-1] != machine[-1]:
            print(f"line {number}: human={row['human']}, judge={'good' if machine[-1] else 'bad'}")
    agree = sum(a == b for a, b in zip(human, machine, strict=True)) / len(rows)
    print(f"{len(rows)} labels · agreement {agree:.1%} · kappa {cohens_kappa(human, machine):.2f}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="evalgate", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(required=True)

    run = sub.add_parser("run", help="run a suite, and compare it if a baseline is given")
    run.add_argument("suite")
    run.add_argument("--baseline", help="saved run to compare with")
    run.add_argument("--out", default=".evalgate/latest.json")
    run.add_argument("--report", help="also write the Markdown report here")
    run.add_argument("--html", help="also write a report page here")
    run.add_argument("--label", default="")
    run.add_argument("--cache", help="folder that saves the app's answers")
    run.add_argument("--app-version", help="label for the app being tested, such as a commit")
    run.add_argument("--replay", action="store_true", help="use saved answers only")
    run.set_defaults(func=cmd_run)

    cal = sub.add_parser("calibrate", help="compare the LLM judge with human labels")
    cal.add_argument("labels")
    cal.set_defaults(func=cmd_calibrate)

    # Windows gives piped output an old code page, and printing "✅" to it would crash the run.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"evalgate: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
