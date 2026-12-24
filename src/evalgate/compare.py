"""Decides whether a new run is really worse than the baseline, or just noisy.

Both runs answer the same cases, so we compare case by case and bootstrap the
differences. The build fails only when the drop is big enough to matter AND the
confidence interval excludes zero. A critical case that breaks always fails.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .models import Gate, Run

WEAK_BELOW = 10  # with fewer cases the interval says little


@dataclass
class Comparison:
    base_score: float
    new_score: float
    low: float
    high: float
    failed: bool
    reasons: list[str] = field(default_factory=list)
    worse: list[tuple[str, float, float]] = field(default_factory=list)
    better: list[tuple[str, float, float]] = field(default_factory=list)
    unmatched: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def delta(self) -> float:
        return self.new_score - self.base_score


def bootstrap_interval(
    deltas: list[float], confidence: float, rounds: int = 4000, seed: int = 7
) -> tuple[float, float]:
    rng, n = random.Random(seed), len(deltas)
    means = sorted(sum(rng.choices(deltas, k=n)) / n for _ in range(rounds))
    tail = (1 - confidence) / 2
    return means[int(tail * rounds)], means[min(rounds - 1, int((1 - tail) * rounds))]


def compare(base: Run, new: Run, gate: Gate) -> Comparison:
    old = {c.id: c for c in base.cases}
    shared = [(old[c.id], c) for c in new.cases if c.id in old]
    # A new question or a new check under an old id would compare two different tests.
    changed = {
        n.id
        for o, n in shared
        if o.fingerprint and n.fingerprint and o.fingerprint != n.fingerprint
    }
    pairs = [(o, n) for o, n in shared if n.id not in changed]
    if not pairs:
        raise ValueError("baseline and new run have no case in common: save a new baseline")

    deltas = [n.score - o.score for o, n in pairs]
    low, high = bootstrap_interval(deltas, gate.confidence)
    count = len(pairs)
    result = Comparison(
        base_score=sum(o.score for o, _ in pairs) / count,
        new_score=sum(n.score for _, n in pairs) / count,
        low=low,
        high=high,
        failed=False,
        worse=sorted(
            ((n.id, o.score, n.score) for o, n in pairs if n.score < o.score),
            key=lambda r: r[2] - r[1],
        ),
        better=[(n.id, o.score, n.score) for o, n in pairs if n.score > o.score],
        # A deleted test must be visible: removing a failing case is not a fix.
        unmatched=sorted(set(old) ^ {c.id for c in new.cases}),
        changed=sorted(changed),
    )
    if count < WEAK_BELOW:
        result.warnings.append(
            f"only {count} cases were compared, so this result is weak. Aim for 30 or more."
        )
    if result.delta <= -gate.max_drop and high < 0:
        result.reasons.append(
            f"score fell {-result.delta:.1%} (limit {gate.max_drop:.1%}), "
            f"and the interval {low:+.1%} to {high:+.1%} excludes zero"
        )
    for o, n in pairs:
        if n.critical and o.pass_rate > 0.5 and n.pass_rate <= 0.5:
            result.reasons.append(f"critical case '{n.id}' broke")
    dropped = [i for i in result.unmatched if i in old and old[i].critical]
    result.reasons += [f"critical case '{i}' was removed" for i in dropped]
    result.reasons += [
        f"critical case '{n.id}' was edited, so save a new baseline"
        for _, n in shared
        if n.id in changed and n.critical
    ]
    result.failed = bool(result.reasons)
    return result


def cohens_kappa(a: list[bool], b: list[bool]) -> float:
    """Agreement between two graders, corrected for agreeing by luck."""
    if len(a) != len(b) or not a:
        raise ValueError("need two equal, non-empty label lists")
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b, strict=True)) / n
    pa, pb = sum(a) / n, sum(b) / n
    expected = pa * pb + (1 - pa) * (1 - pb)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)
