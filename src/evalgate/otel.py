"""Reads an agent's tool calls from an OpenTelemetry trace.

Input is the standard OTLP JSON shape (resourceSpans > scopeSpans > spans). Tool calls are the
spans that follow the GenAI conventions: gen_ai.operation.name is "execute_tool". Those
conventions are still marked as in development, so the attribute names live here and only here.
https://github.com/open-telemetry/semantic-conventions-genai
"""

from __future__ import annotations

import json
from typing import Any

from .models import Step

OPERATION, TOOL = "gen_ai.operation.name", "gen_ai.tool.name"
ARGUMENTS = "gen_ai.tool.call.arguments"


def _value(raw: dict[str, Any]) -> Any:
    """OTLP wraps each value in its type, and writes whole numbers as strings."""
    if "intValue" in raw:
        return int(raw["intValue"])
    if "kvlistValue" in raw:
        return {i["key"]: _value(i["value"]) for i in raw["kvlistValue"].get("values", [])}
    if "arrayValue" in raw:
        return [_value(i) for i in raw["arrayValue"].get("values", [])]
    return next(iter(raw.values()), None)


def _arguments(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {"raw": value}
    if value is None:
        return {}
    return value if isinstance(value, dict) else {"raw": value}


def steps_from_trace(trace: dict[str, Any]) -> list[Step]:
    spans = [
        span
        for resource in trace.get("resourceSpans", [])
        for scope in resource.get("scopeSpans", [])
        for span in scope.get("spans", [])
    ]
    if not spans:  # broken tracing must not look like an agent that used no tools
        raise ValueError("the trace has no spans")
    steps = []
    for span in sorted(spans, key=lambda s: int(s.get("startTimeUnixNano", 0))):
        found = {a["key"]: _value(a["value"]) for a in span.get("attributes", [])}
        if found.get(OPERATION) == "execute_tool":
            tool = found.get(TOOL) or span.get("name", "").removeprefix("execute_tool ")
            steps.append(Step(tool=tool, args=_arguments(found.get(ARGUMENTS))))
    return steps
