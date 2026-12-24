"""Do step checks catch agent bugs that text checks miss? 8 planted bugs, with and without them.

python benchmarks/agent_benchmark.py

The numbers are saved to results/agent_benchmark.json.
"""

import json
import os
import random
import sys
from pathlib import Path

from evalgate.compare import compare
from evalgate.models import STEP_CHECKS, Suite
from evalgate.runner import run_suite

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/agent_benchmark.json"
sys.path.insert(0, str(ROOT))

# Called in this process, not in workers, so that the seed controls the agent's randomness.
from examples.invoice_agent.app import run as agent  # noqa: E402

BUGS = [
    "skips_validation",
    "exports_anyway",
    "only_says_exported",
    "loops",
    "never_asks",
    "always_asks",
    "ignores_limit",
    "deletes_original",
]
SEED = 2026


def load_suite(with_steps: bool) -> Suite:
    suite = Suite.load(ROOT / "examples/invoice_agent/suite.yaml")
    suite.workers = 1  # one thread, so the seed makes the result repeatable
    if not with_steps:
        for case in suite.cases:
            case.checks = [c for c in case.checks if c.type not in STEP_CHECKS]
    return suite


def measure(with_steps: bool, unchanged_runs: int) -> dict:
    random.seed(SEED)
    suite = load_suite(with_steps)
    os.environ["INVOICE_AGENT_BUG"] = ""  # no bug
    base = run_suite(suite, app=agent)
    bugs = {}
    for bug in BUGS:
        os.environ["INVOICE_AGENT_BUG"] = bug
        bugs[bug] = compare(base, run_suite(suite, app=agent), suite.gate).failed
    os.environ["INVOICE_AGENT_BUG"] = ""
    alarms = sum(
        compare(base, run_suite(suite, app=agent), suite.gate).failed for _ in range(unchanged_runs)
    )
    return {"bugs_blocked": sum(bugs.values()), "false_alarms": alarms, "bugs": bugs}


def main(out: Path = RESULTS, unchanged_runs: int = 1000) -> dict:
    data = {
        "seed": SEED,
        "bugs_planted": len(BUGS),
        "unchanged_runs": unchanged_runs,
        "text_checks_only": measure(False, unchanged_runs),
        "with_step_checks": measure(True, unchanged_runs),
    }
    print("| Planted bug | Text checks only | With step checks |\n| --- | --- | --- |")
    for bug in BUGS:
        cells = (data[k]["bugs"][bug] for k in ("text_checks_only", "with_step_checks"))
        print(f"| {bug} | {' | '.join('blocked' if c else 'missed' for c in cells)} |")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in data.items() if not isinstance(v, dict)}))
    for k in ("text_checks_only", "with_step_checks"):
        print(k, data[k]["bugs_blocked"], "blocked,", data[k]["false_alarms"], "false alarms")
    return data


if __name__ == "__main__":
    main()
