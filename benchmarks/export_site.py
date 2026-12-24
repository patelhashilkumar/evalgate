"""Run the benchmarks and save the results for the demo page (site/data.js, site/report.html)."""

import json
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "benchmarks")]

from agent_benchmark import agent, load_suite  # noqa: E402
from gate_benchmark import BUGS  # noqa: E402

from evalgate.compare import compare  # noqa: E402
from evalgate.models import Suite  # noqa: E402
from evalgate.report import html  # noqa: E402
from evalgate.runner import run_suite  # noqa: E402
from examples.library_bot.app import answer  # noqa: E402


def main() -> None:
    random.seed(2026)
    suite = Suite.load(ROOT / "examples/library_bot/suite.yaml")
    suite.workers = 1
    os.environ.pop("LIBRARY_BOT_BUG", None)
    base = run_suite(suite, app=answer)
    out = {}
    for bug in [*BUGS, "none"]:
        os.environ["LIBRARY_BOT_BUG"] = "" if bug == "none" else bug
        run = run_suite(suite, app=answer)
        result = compare(base, run, suite.gate)
        cases = {c.id: c for c in run.cases}
        worse = []
        for cid, before, after in result.worse[:6]:
            bad = next(a for a in cases[cid].attempts if a.score < 1)
            why = bad.error or "; ".join(
                f"{c.type}: {c.detail}" for c in bad.checks if not c.passed
            )
            worse.append([cases[cid].input, before, after, why, bad.output])
        out[bug] = {
            "failed": result.failed,
            "base": result.base_score,
            "new": result.new_score,
            "low": result.low,
            "high": result.high,
            "reasons": result.reasons,
            "worse": worse,
            "worseCount": len(result.worse),
        }
    data = {
        "cases": len(suite.cases),
        "repeats": suite.repeats,
        "maxDrop": suite.gate.max_drop,
        "runs": out,
    }
    (ROOT / "site/data.js").write_text(
        "window.EVALGATE = " + json.dumps(data, indent=1).replace("<", "\\u003c") + ";\n",
        encoding="utf-8",
    )

    # A real report: this agent exports invoices before asking a person, but its text looks fine.
    suite = load_suite(with_steps=True)
    os.environ["INVOICE_AGENT_BUG"] = ""
    base = run_suite(suite, app=agent)
    os.environ["INVOICE_AGENT_BUG"] = "exports_anyway"
    run = run_suite(suite, app=agent)
    (ROOT / "site/report.html").write_text(
        html(run, compare(base, run, suite.gate)), encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
