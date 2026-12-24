"""How often does the gate block unchanged code? 20 runs are too few to see a rare mistake.

python benchmarks/false_alarms.py     (takes a few minutes)

Makes 100 baselines and compares each with 100 fresh runs of the same code. The numbers are saved
to results/false_alarms.json.
"""

import json
import os
import random
import sys
from pathlib import Path

from evalgate.compare import compare
from evalgate.models import Suite
from evalgate.runner import run_suite

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/false_alarms.json"
sys.path.insert(0, str(ROOT))

from examples.library_bot.app import answer  # noqa: E402

SEED = 2026


def main(out: Path = RESULTS, baselines: int = 100, runs_each: int = 100) -> dict:
    random.seed(SEED)
    suite = Suite.load(ROOT / "examples/library_bot/suite.yaml")
    suite.workers = 1  # one thread, so the seed makes the result repeatable
    os.environ["LIBRARY_BOT_BUG"] = ""  # no bug
    total = from_score = from_critical = 0
    for _ in range(baselines):
        base = run_suite(suite, app=answer)
        for _ in range(runs_each):
            result = compare(base, run_suite(suite, app=answer), suite.gate)
            total += result.failed
            from_score += any(r.startswith("score") for r in result.reasons)
            from_critical += any(r.startswith("critical") for r in result.reasons)
    data = {
        "seed": SEED,
        "baselines": baselines,
        "unchanged_runs": baselines * runs_each,
        "false_alarms": total,
        "from_score_drop": from_score,
        "from_critical_case": from_critical,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(data, indent=1))
    return data


if __name__ == "__main__":
    main()
