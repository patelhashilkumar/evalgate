"""Data shapes for suites (what to test) and runs (what happened)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

CheckType = Literal[
    "contains",
    "not_contains",
    "regex",
    "json_fields",
    "refuses",
    "max_latency_ms",
    "judge",
    "tool_called",
    "tool_not_called",
    "tool_order",
    "max_steps",
]
STEP_CHECKS = {"tool_called", "tool_not_called", "tool_order", "max_steps"}


class Strict(BaseModel):
    # A typo in a suite must be an error, not a check that silently never runs.
    model_config = ConfigDict(extra="forbid")


class Check(Strict):
    type: CheckType
    value: Any = None

    @model_validator(mode="after")
    def _needs_value(self) -> Check:
        if self.type != "refuses" and self.value in (None, "", []):
            raise ValueError(f"check '{self.type}' needs a value")
        if self.type == "max_steps" and (type(self.value) is not int or self.value < 0):
            raise ValueError("max_steps needs a whole number, 0 or more")
        if self.type == "tool_order" and not (
            isinstance(self.value, list) and len(self.value) >= 2
        ):
            raise ValueError("tool_order needs a list of at least two tools")
        return self


class Case(Strict):
    id: str
    input: str
    checks: list[Check] = Field(min_length=1)
    tags: list[str] = []
    critical: bool = False

    def fingerprint(self) -> str:
        """Changes when the question or its checks change, so old scores are not reused."""
        text = self.model_dump_json(include={"input", "checks"})
        return hashlib.sha256(text.encode()).hexdigest()[:16]


class Target(Strict):
    """Exactly one way to call the app under test."""

    python: str | None = None  # "package.module:function"
    http: str | None = None  # POST {"input": ...}

    @model_validator(mode="after")
    def _one(self) -> Target:
        if (self.python is None) == (self.http is None):
            raise ValueError("target needs exactly one of 'python' or 'http'")
        return self


class Gate(Strict):
    max_drop: float = Field(0.03, ge=0, le=1)
    confidence: float = Field(0.95, gt=0.5, lt=1)


class Suite(Strict):
    name: str
    target: Target
    repeats: int = Field(3, ge=1, le=50)
    workers: int = Field(8, ge=1, le=64)
    timeout_s: float = Field(30, gt=0)
    retries: int = Field(2, ge=0, le=10)
    gate: Gate = Gate()
    cases: list[Case] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique_ids(self) -> Suite:
        ids = [c.id for c in self.cases]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate case ids: {', '.join(dupes)}")
        return self

    @classmethod
    def load(cls, path: str | Path) -> Suite:
        return cls.model_validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))


class CheckResult(BaseModel):
    type: str
    passed: bool
    detail: str = ""


class Step(BaseModel):
    """One tool call made by an agent."""

    tool: str
    args: dict[str, Any] = {}


class Attempt(BaseModel):
    output: str = ""
    steps: list[Step] | None = None  # None: the app did not report any. []: it used no tools.
    latency_ms: float = 0
    cost: float = 0
    error: str | None = None
    checks: list[CheckResult] = []

    @property
    def score(self) -> float:
        if self.error or not self.checks:
            return 0.0
        return sum(c.passed for c in self.checks) / len(self.checks)


class CaseResult(BaseModel):
    id: str
    input: str
    tags: list[str] = []
    critical: bool = False
    fingerprint: str = ""  # empty in runs saved by version 0.1
    attempts: list[Attempt]

    @property
    def score(self) -> float:
        return sum(a.score for a in self.attempts) / len(self.attempts)

    @property
    def pass_rate(self) -> float:
        return sum(a.score == 1 for a in self.attempts) / len(self.attempts)


class Run(BaseModel):
    suite: str
    label: str = ""
    cases: list[CaseResult]

    @property
    def score(self) -> float:
        return sum(c.score for c in self.cases) / len(self.cases)

    @property
    def cost(self) -> float:
        return sum(a.cost for c in self.cases for a in c.attempts)

    @property
    def dead(self) -> str | None:
        """The first error, if the app never gave a single answer."""
        errors = [a.error for c in self.cases for a in c.attempts]
        return errors[0] if errors and all(errors) else None

    def latency(self, q: float) -> float:
        values = sorted(a.latency_ms for c in self.cases for a in c.attempts)
        return values[min(len(values) - 1, int(q * len(values)))]

    def save(self, path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.model_dump_json(indent=1), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> Run:
        return cls.model_validate_json(Path(path).read_text(encoding="utf-8"))
