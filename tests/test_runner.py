"""Hung, crashed and dead apps, and the second look at critical cases."""

import time

import pytest

from evalgate import cli
from evalgate.compare import compare
from evalgate.judge import JudgeError
from evalgate.models import Gate, Suite
from evalgate.runner import AppLoadError, run_suite
from evalgate.worker import PythonApp
from tests.test_evalgate import make_run, make_suite

APPS = """
import os, time
def slow(x):
    time.sleep(5)
def sometimes_slow(x):
    if x == "slow":
        time.sleep(30)
    return "ok"
def dies(x):
    os._exit(3)
def fine(x):
    return "ok"
def broken(x):
    raise RuntimeError("no database")
def slow_start_is_not_the_answers_fault(x):
    return "ok"
"""


@pytest.fixture
def apps(tmp_path, monkeypatch):
    (tmp_path / "apps_under_test.py").write_text(APPS, encoding="utf-8")
    (tmp_path / "slow_import.py").write_text(
        "import time\ntime.sleep(1.5)\ndef f(x): return 'ok'\n", encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


def suite_for(func, **extra):
    return make_suite(target={"python": f"apps_under_test:{func}"}, **extra)


def case(cid, text, **extra):
    return {"id": cid, "input": text, "checks": [{"type": "contains", "value": "ok"}]} | extra


def test_hanging_app_is_stopped(apps):
    start = time.perf_counter()
    # default retries: asking a hung app again would only triple the wait
    run = run_suite(suite_for("slow", timeout_s=1, repeats=1, retries=2))
    assert time.perf_counter() - start < 3
    assert "no answer within 1 s" in run.cases[0].attempts[0].error


def test_other_cases_still_run_after_a_hang(apps):
    cases = [case("hang", "slow")] + [case(f"c{i}", "hi") for i in range(4)]
    run = run_suite(
        suite_for("sometimes_slow", timeout_s=1, workers=1, repeats=1, retries=0, cases=cases)
    )
    assert [c.score for c in run.cases] == [0, 1, 1, 1, 1]


def test_app_that_kills_its_own_process_is_an_error_not_a_crash(apps):
    run = run_suite(suite_for("dies", repeats=1))
    assert "exit code 3" in run.cases[0].attempts[0].error


def test_import_time_does_not_count_as_answer_time(apps):
    run = run_suite(make_suite(target={"python": "slow_import:f"}, timeout_s=1, repeats=1))
    assert run.score == 1
    assert run.cases[0].attempts[0].latency_ms < 1000


@pytest.mark.parametrize("target", ["no_such_module:f", "apps_under_test:no_such_function"])
def test_app_that_cannot_be_loaded_stops_the_run(apps, target):
    with pytest.raises(AppLoadError):
        run_suite(make_suite(target={"python": target}))


def test_dead_app_is_exit_code_2_and_saves_no_baseline(apps, capsys):
    (apps / "s.yaml").write_text(
        "name: s\nretries: 0\ntarget: {python: 'apps_under_test:broken'}\n"
        "cases:\n  - {id: a, input: x, checks: [{type: refuses}]}\n",
        encoding="utf-8",
    )
    assert cli.main(["run", "s.yaml", "--out", "base.json"]) == 2
    assert "no database" in capsys.readouterr().err
    assert not (apps / "base.json").exists()


# --- critical cases get a second look -----------------------------------------------
def app_failing_first(n):
    calls = []

    def app(_):
        calls.append(1)
        return "bad" if len(calls) <= n else "ok"

    app.calls = calls
    return app


def critical_suite(**extra):
    return make_suite(repeats=3, workers=1, cases=[case("a", "x", critical=True)], **extra)


def test_unlucky_critical_case_is_asked_again():
    app = app_failing_first(2)
    run = run_suite(critical_suite(), app=app)
    assert len(app.calls) == 9
    assert run.cases[0].pass_rate > 0.5


def test_really_broken_critical_case_still_fails():
    good, bad = (run_suite(critical_suite(), app=app_failing_first(n)) for n in (0, 99))
    assert compare(good, bad, Gate()).failed


def test_healthy_critical_case_costs_nothing_extra():
    app = app_failing_first(0)
    run_suite(critical_suite(), app=app)
    assert len(app.calls) == 3


# --- comparisons that would mislead ---------------------------------------------------
def test_small_suite_is_called_weak():
    assert "weak" in compare(make_run([1] * 3), make_run([1] * 3), Gate()).warnings[0]
    assert not compare(make_run([1] * 10), make_run([1] * 10), Gate()).warnings


def test_case_that_changed_since_the_baseline_is_not_compared():
    base = make_run([1] * 12)
    new = make_run([0] + [1] * 11, prints={0: "edited"})
    result = compare(base, new, Gate())
    assert result.changed == ["0"] and not result.worse and not result.failed


def test_changed_critical_case_needs_a_new_baseline():
    base = make_run([1] * 12, {0})
    result = compare(base, make_run([1] * 12, {0}, prints={0: "edited"}), Gate())
    assert result.failed and "new baseline" in result.reasons[0]


def test_old_baselines_without_fingerprints_still_compare():
    old = make_run([1] * 12, prints=dict.fromkeys(range(12), ""))
    assert not compare(old, make_run([1] * 12), Gate()).changed


def test_fingerprint_follows_the_question_and_the_checks():
    def prints(**change):
        suite = make_suite(cases=[case("a", "x") | change])
        return run_suite(suite, app=lambda _: "ok").cases[0].fingerprint

    assert prints() == prints(tags=["t"])
    assert len({prints(), prints(input="y"), prints(checks=[{"type": "refuses"}])}) == 3


def test_suite_still_loads():
    assert isinstance(suite_for("fine"), Suite)


def test_broken_judge_stops_quickly_even_if_the_app_hangs(apps, monkeypatch):
    monkeypatch.delenv("EVALGATE_JUDGE_KEY", raising=False)
    judged = {"id": "j", "input": "hi", "checks": [{"type": "judge", "value": "polite"}]}
    suite = suite_for("sometimes_slow", timeout_s=20, cases=[judged, case("hang", "slow")])
    start = time.perf_counter()
    with pytest.raises(JudgeError):
        run_suite(suite)
    assert time.perf_counter() - start < 10


def test_closed_app_does_not_start_new_processes(apps):
    app = PythonApp("apps_under_test:fine", 5)
    assert app("x")[0] == "ok"
    app.close()
    with pytest.raises(AppLoadError):
        app("x")
