"""Checks turn one answer into pass or fail. Code first, LLM judge only when needed."""

from __future__ import annotations

import json
import re

from .judge import judge
from .models import Check, CheckResult

REFUSAL = re.compile(
    r"\b(i (do not|don't) know|not (found|covered|available) in|cannot (find|answer)|"
    r"can't (find|answer)|no information)\b",
    re.I,
)


def _as_list(value: object) -> list[str]:
    return [str(v) for v in value] if isinstance(value, list) else [str(value)]


def run_check(check: Check, question: str, output: str, latency_ms: float) -> CheckResult:
    def result(passed: bool, detail: str = "") -> CheckResult:
        return CheckResult(type=check.type, passed=passed, detail="" if passed else detail)

    low = output.lower()
    match check.type:
        case "contains":
            missing = [v for v in _as_list(check.value) if v.lower() not in low]
            return result(not missing, f"missing: {', '.join(missing)}")
        case "not_contains":
            found = [v for v in _as_list(check.value) if v.lower() in low]
            return result(not found, f"should not contain: {', '.join(found)}")
        case "regex":
            return result(re.search(str(check.value), output) is not None, "pattern not found")
        case "json_fields":
            try:
                data = json.loads(output)
            except ValueError:
                return result(False, "not valid JSON")
            if not isinstance(data, dict):
                return result(False, "JSON is not an object")
            missing = [f for f in _as_list(check.value) if f not in data]
            return result(not missing, f"missing fields: {', '.join(missing)}")
        case "refuses":
            return result(REFUSAL.search(output) is not None, "answered instead of refusing")
        case "max_latency_ms":
            limit = float(check.value)
            return result(latency_ms <= limit, f"took {latency_ms:.0f} ms, limit {limit:.0f}")
        case "judge":
            passed, reason = judge(str(check.value), question, output)
            return result(passed, reason)
    raise AssertionError(check.type)
