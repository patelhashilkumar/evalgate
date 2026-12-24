"""How good is the gate? Seed 10 bugs, then run it 20 times on unchanged code.

python benchmarks/gate_benchmark.py
"""

import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evalgate.compare import compare
from evalgate.models import Suite
from evalgate.runner import run_suite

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


def main() -> None:
    random.seed(2026)
    suite = Suite.load("examples/library_bot/suite.yaml")
    suite.workers = 1  # one thread, so the seed makes the result repeatable
    os.environ.pop("LIBRARY_BOT_BUG", None)
    base = run_suite(suite)

    print(f"baseline score {base.score:.1%}\n\n| Seeded bug | Score change | Blocked |")
    print("| --- | --- | --- |")
    caught = 0
    for bug in BUGS:
        os.environ["LIBRARY_BOT_BUG"] = bug
        result = compare(base, run_suite(suite), suite.gate)
        caught += result.failed
        print(f"| {bug} | {result.delta:+.1%} | {'yes' if result.failed else 'no'} |")
    os.environ.pop("LIBRARY_BOT_BUG")

    alarms = sum(compare(base, run_suite(suite), suite.gate).failed for _ in range(20))
    print(f"\ncaught {caught} of {len(BUGS)} seeded bugs")
    print(f"false alarms in 20 unchanged runs: {alarms}")


if __name__ == "__main__":
    main()
