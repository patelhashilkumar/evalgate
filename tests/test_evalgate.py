import http.server
import json
import os
import subprocess
import sys
import threading

import pytest
from pydantic import ValidationError

from evalgate import checks, cli, judge
from evalgate.compare import bootstrap_interval, cohens_kappa, compare
from evalgate.models import Attempt, CaseResult, Check, CheckResult, Gate, Run, Suite
from evalgate.report import markdown
from evalgate.runner import run_suite


def make_suite(**extra):
    data = {
        "name": "s",
        "target": {"python": "x:y"},
        "retries": 0,
        "repeats": 2,
        "cases": [{"id": "a", "input": "hi", "checks": [{"type": "contains", "value": "ok"}]}],
    }
    return Suite.model_validate(data | extra)


def make_run(scores, critical=(), output="", prints=None):
    def attempt(s):
        return Attempt(output=output, checks=[CheckResult(type="contains", passed=bool(s))])

    return Run(
        suite="s",
        cases=[
            CaseResult(
                id=str(i),
                input="",
                critical=i in critical,
                attempts=[attempt(s)],
                fingerprint=(prints or {}).get(i, "same"),
            )
            for i, s in enumerate(scores)
        ],
    )


# --- suite files ---------------------------------------------------------------
def test_typo_in_suite_is_an_error():
    with pytest.raises(ValidationError):
        make_suite(repeat=3)


def test_duplicate_ids_are_an_error():
    case = {"id": "a", "input": "x", "checks": [{"type": "refuses"}]}
    with pytest.raises(ValidationError, match="duplicate"):
        make_suite(cases=[case, case])


def test_check_without_value_is_an_error():
    with pytest.raises(ValidationError):
        Check(type="contains")


# --- checks --------------------------------------------------------------------
@pytest.mark.parametrize(
    ("kind", "value", "output", "passed"),
    [
        ("contains", ["One", "two"], "one TWO", True),
        ("contains", ["one", "two"], "one", False),
        ("not_contains", "secret", "my SECRET", False),
        ("regex", r"\d{3}", "abc 123", True),
        ("json_fields", ["a"], '{"a": 1}', True),
        ("json_fields", ["a"], "[1]", False),
        ("json_fields", ["a"], "oops", False),
        ("refuses", None, "I don't know.", True),
        ("refuses", None, "It costs 5.", False),
        ("max_latency_ms", 10, "", False),
    ],
)
def test_checks(kind, value, output, passed):
    check = Check(type=kind, value=value)
    assert checks.run_check(check, "q", output, latency_ms=50).passed is passed


# --- judge ---------------------------------------------------------------------
def test_verdict_parsing():
    assert judge.parse_verdict('```json\n{"reason": "fine", "pass": true}\n```') == (True, "fine")
    for bad in ("no json", '{"pass": "false"}', "{}"):
        with pytest.raises(judge.JudgeError):
            judge.parse_verdict(bad)


def test_broken_judge_stops_the_run(monkeypatch):
    monkeypatch.delenv("EVALGATE_JUDGE_KEY", raising=False)
    suite = make_suite(
        cases=[{"id": "a", "input": "x", "checks": [{"type": "judge", "value": "polite"}]}]
    )
    with pytest.raises(judge.JudgeError):
        run_suite(suite, app=lambda _: "hello")


# --- runner --------------------------------------------------------------------
def test_crash_scores_zero_and_is_recorded():
    def app(_):
        raise RuntimeError("boom")

    run = run_suite(make_suite(), app=app)
    assert run.score == 0
    assert "boom" in run.cases[0].attempts[0].error


def test_retry_recovers_from_one_failure():
    calls = []

    def app(_):
        calls.append(1)
        if len(calls) == 1:
            raise TimeoutError
        return {"output": "ok", "cost": 0.5}

    run = run_suite(make_suite(retries=1, repeats=1), app=app)
    assert (run.score, run.cost) == (1, 0.5)


def test_http_target():
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"output": f"ok {body['input']}"}).encode())

        def log_message(self, *_):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/"
        run = run_suite(make_suite(target={"http": url}))
    finally:
        server.shutdown()
        server.server_close()
    assert run.score == 1


# --- the gate ------------------------------------------------------------------
def test_large_drop_fails():
    result = compare(make_run([1] * 20), make_run([0] * 8 + [1] * 12), Gate())
    assert result.failed and len(result.worse) == 8


def test_identical_runs_pass():
    assert not compare(make_run([1, 0, 1]), make_run([1, 0, 1]), Gate()).failed


def test_one_flaky_case_is_treated_as_noise():
    result = compare(make_run([1] * 20), make_run([0] + [1] * 19), Gate())
    assert result.delta < -Gate().max_drop and not result.failed


def test_one_critical_case_is_enough_to_fail():
    base, new = make_run([1] * 20, {0}), make_run([0] + [1] * 19, {0})
    assert compare(base, new, Gate()).failed


def test_removing_a_critical_case_fails():
    result = compare(make_run([1, 1], {1}), make_run([1]), Gate())
    assert result.failed and result.unmatched == ["1"]


def test_interval_contains_the_mean():
    low, high = bootstrap_interval([-1, 0, 0, 1, 0, -1], 0.95)
    assert low <= -1 / 6 <= high


def test_kappa():
    assert cohens_kappa([True, False], [True, False]) == 1
    assert cohens_kappa([True, True, False, False], [True, False, True, False]) == 0


# --- report and command line -----------------------------------------------------
def test_report_neutralises_app_output():
    new = make_run([0] * 5, output="@everyone | <script>")
    text = markdown(new, compare(make_run([1] * 5), new, Gate()))
    assert "blocked" in text
    assert "<script>" not in text and "@everyone" not in text


def test_cli_exit_codes(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "gate_demo_app.py").write_text(
        "import os\ndef f(x): return os.environ.get('REPLY', 'ok')\n"
    )
    cases = "".join(
        f"  - {{id: c{i}, input: x, checks: [{{type: contains, value: ok}}]}}\n" for i in range(5)
    )
    (tmp_path / "s.yaml").write_text(
        f"name: s\ntarget: {{python: 'gate_demo_app:f'}}\ncases:\n{cases}"
    )
    assert cli.main(["run", "s.yaml", "--out", "base.json"]) == 0
    assert cli.main(["run", "s.yaml", "--baseline", "base.json"]) == 0
    monkeypatch.setenv("REPLY", "bad")
    assert cli.main(["run", "s.yaml", "--baseline", "base.json", "--report", "r.md"]) == 1
    assert "blocked" in (tmp_path / "r.md").read_text(encoding="utf-8")
    assert cli.main(["run", "missing.yaml"]) == 2


def test_output_survives_a_windows_code_page(tmp_path):
    """Windows gives piped output an old code page that has no tick mark or Hindi letters."""
    (tmp_path / "hindi_app.py").write_text("def f(x): return 'नमस्ते'\n", encoding="utf-8")
    (tmp_path / "s.yaml").write_text(
        "name: s\ntarget: {python: 'hindi_app:f'}\n"
        "cases:\n  - {id: a, input: x, checks: [{type: contains, value: नमस्ते}]}\n",
        encoding="utf-8",
    )
    env = os.environ | {"PYTHONIOENCODING": "cp1252"}

    def run(*args):
        command = [sys.executable, "-m", "evalgate.cli", "run", "s.yaml", *args]
        return subprocess.run(command, cwd=tmp_path, env=env, capture_output=True)

    assert run("--out", "base.json").returncode == 0
    result = run("--baseline", "base.json")
    assert result.returncode == 0, result.stderr
    assert "✅" in result.stdout.decode("utf-8")
