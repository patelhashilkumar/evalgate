"""Run the benchmark and save every run for the demo page (site/data.js)."""

import json
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "benchmarks")]

from gate_benchmark import BUGS  # noqa: E402

from evalgate.compare import compare  # noqa: E402
from evalgate.models import Suite  # noqa: E402
from evalgate.runner import run_suite  # noqa: E402


def main() -> None:
    random.seed(2026)
    suite = Suite.load(ROOT / "examples/library_bot/suite.yaml")
    suite.workers = 1
    os.environ.pop("LIBRARY_BOT_BUG", None)
    base = run_suite(suite)
    out = {}
    for bug in [*BUGS, "none"]:
        os.environ["LIBRARY_BOT_BUG"] = "" if bug == "none" else bug
        run = run_suite(suite)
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


if __name__ == "__main__":
    main()
