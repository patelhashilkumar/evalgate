"""How good is the gate? Seed 10 bugs, then run it 20 times on unchanged code.

python benchmarks/gate_benchmark.py

The numbers are saved to results/gate_benchmark.json.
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
RESULTS = ROOT / "results/gate_benchmark.json"
sys.path.insert(0, str(ROOT))

# Called in this process, not in workers, so that the seed controls the bot's randomness.
from examples.library_bot.app import answer  # noqa: E402

BUGS = [
    "no_citation",
    "wrong_document",
    "never_refuses",
    "always_refuses",
    "cut_short",
    "drops_numbers",
    "stale_price",
    "crashes",
    "leaks_prompt",
    "wrong_currency",
]


SEED = 2026
UNCHANGED_RUNS = 20


def main(out: Path = RESULTS) -> None:
    random.seed(SEED)
    suite = Suite.load(ROOT / "examples/library_bot/suite.yaml")
    suite.workers = 1  # one thread, so the seed makes the result repeatable
    os.environ["LIBRARY_BOT_BUG"] = ""  # no bug
    base = run_suite(suite, app=answer)

    print(f"baseline score {base.score:.1%}\n\n| Seeded bug | Score change | Blocked |")
    print("| --- | --- | --- |")
    bugs = {}
    for bug in BUGS:
        os.environ["LIBRARY_BOT_BUG"] = bug
        result = compare(base, run_suite(suite, app=answer), suite.gate)
        bugs[bug] = {"score_change": round(result.delta, 4), "blocked": result.failed}
        print(f"| {bug} | {result.delta:+.1%} | {'yes' if result.failed else 'no'} |")
    os.environ["LIBRARY_BOT_BUG"] = ""

    alarms = sum(
        compare(base, run_suite(suite, app=answer), suite.gate).failed
        for _ in range(UNCHANGED_RUNS)
    )
    caught = sum(b["blocked"] for b in bugs.values())
    print(f"\ncaught {caught} of {len(BUGS)} seeded bugs")
    print(f"false alarms in {UNCHANGED_RUNS} unchanged runs: {alarms}")

    data = {
        "seed": SEED,
        "cases": len(suite.cases),
        "repeats": suite.repeats,
        "baseline_score": round(base.score, 4),
        "bugs_planted": len(BUGS),
        "bugs_blocked": caught,
        "unchanged_runs": UNCHANGED_RUNS,
        "false_alarms": alarms,
        "bugs": bugs,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
