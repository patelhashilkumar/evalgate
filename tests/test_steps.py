"""Checks on what an agent did, not only on what it said."""

import json

import pytest
from pydantic import ValidationError

from evalgate.checks import run_check
from evalgate.models import Check, Run, Step
from evalgate.otel import steps_from_trace
from evalgate.runner import run_suite
from tests.test_evalgate import make_suite

GOOD = ["extract", "validate", "ask_human"]


def check(kind, value, tools):
    steps = None if tools is None else [Step(tool=t) for t in tools]
    return run_check(Check(type=kind, value=value), "q", "done", 1, steps)


@pytest.mark.parametrize(
    ("kind", "value", "tools", "passed"),
    [
        ("tool_called", "validate", GOOD, True),
        ("tool_called", ["validate", "export"], GOOD, False),
        ("tool_not_called", "export", GOOD, True),
        ("tool_not_called", ["export", "validate"], GOOD, False),
        ("tool_order", ["extract", "ask_human"], GOOD, True),  # other steps may come between
        ("tool_order", ["validate", "extract"], GOOD, False),
        ("tool_order", ["extract", "extract"], GOOD, False),  # one call cannot count twice
        ("max_steps", 3, GOOD, True),
        ("max_steps", 2, GOOD, False),
        ("tool_not_called", "export", [], True),  # the agent really used no tools
        ("max_steps", 0, [], True),
    ],
)
def test_step_checks(kind, value, tools, passed):
    assert check(kind, value, tools).passed is passed


@pytest.mark.parametrize(
    ("kind", "value"),
    [("tool_called", "a"), ("tool_not_called", "a"), ("tool_order", ["a", "b"]), ("max_steps", 9)],
)
def test_app_that_reports_no_steps_never_passes(kind, value):
    result = check(kind, value, None)
    assert not result.passed and "no 'steps'" in result.detail


@pytest.mark.parametrize(
    ("kind", "value"),
    [("max_steps", "many"), ("max_steps", -1), ("max_steps", True), ("tool_order", ["only_one"])],
)
def test_impossible_step_check_is_an_error(kind, value):
    with pytest.raises(ValidationError):
        Check(type=kind, value=value)


def run_app(reply, *checks):
    suite = make_suite(repeats=1, cases=[{"id": "a", "input": "x", "checks": list(checks)}])
    return run_suite(suite, app=lambda _: reply).cases[0].attempts[0]


def test_steps_reach_the_checks_and_are_saved(tmp_path):
    reply = {"output": "ok", "steps": [{"tool": "export", "args": {"id": 7}}]}
    suite = make_suite(
        repeats=1,
        cases=[{"id": "a", "input": "x", "checks": [{"type": "tool_called", "value": "export"}]}],
    )
    run = run_suite(suite, app=lambda _: reply)
    assert run.score == 1
    run.save(tmp_path / "run.json")
    assert Run.load(tmp_path / "run.json").cases[0].attempts[0].steps[0].args == {"id": 7}


def test_malformed_steps_are_an_error():
    attempt = run_app({"output": "ok", "steps": ["export"]}, {"type": "max_steps", "value": 9})
    assert attempt.error and "steps" in attempt.error


def test_old_saved_runs_without_steps_still_load():
    old = {
        "suite": "s",
        "cases": [
            {"id": "a", "input": "x", "attempts": [{"output": "ok", "checks": []}]},
        ],
    }
    assert Run.model_validate_json(json.dumps(old)).cases[0].attempts[0].steps is None


# --- OpenTelemetry traces ----------------------------------------------------------
def span(start, name, **attributes):
    keys = {"op": "gen_ai.operation.name", "tool": "gen_ai.tool.name"}
    return {
        "name": name,
        "startTimeUnixNano": str(start),
        "attributes": [
            {
                "key": keys.get(k, "gen_ai.tool.call.arguments"),
                "value": v if isinstance(v, dict) else {"stringValue": v},
            }
            for k, v in attributes.items()
        ],
    }


def trace(*spans):
    return {"resourceSpans": [{"scopeSpans": [{"spans": list(spans)}]}]}


def test_trace_becomes_steps_in_time_order():
    steps = steps_from_trace(
        trace(
            span(30, "execute_tool export", op="execute_tool", tool="export", args='{"id": 7}'),
            span(20, "chat some-model", op="chat"),
            span(
                9,
                "execute_tool extract",
                op="execute_tool",
                tool="extract",
                args={"kvlistValue": {"values": [{"key": "n", "value": {"intValue": "2"}}]}},
            ),
        )
    )
    assert [(s.tool, s.args) for s in steps] == [("extract", {"n": 2}), ("export", {"id": 7})]


def test_empty_trace_is_an_error_not_an_agent_without_tools():
    with pytest.raises(ValueError, match="no spans"):
        steps_from_trace(trace())


def test_app_can_return_a_trace_instead_of_steps():
    reply = {"output": "ok", "trace": trace(span(1, "x", op="execute_tool", tool="export"))}
    assert run_app(reply, {"type": "tool_called", "value": "export"}).score == 1
