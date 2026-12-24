"""Replaying saved answers, and the HTML report."""

import pytest

from evalgate import cli
from evalgate.cache import AnswerCache, CacheMiss
from evalgate.compare import compare
from evalgate.models import Case, Check, Gate, Suite
from evalgate.report import html
from evalgate.runner import run_once, run_suite
from tests.test_evalgate import make_run, make_suite


def counting_app(reply="ok"):
    calls = []

    def app(text):
        calls.append(text)
        if isinstance(reply, Exception):
            raise reply
        return reply

    app.calls = calls
    return app


def case(text="hi", value="ok"):
    return Case(id="a", input=text, checks=[Check(type="contains", value=value)])


def ask(app, folder, text="hi", version="v1", repeat=0, value="ok", replay=False):
    cache = AnswerCache(folder, "suite", version, replay)
    return run_once(app, case(text, value), 0, cache, repeat)


# --- cache ----------------------------------------------------------------------
def test_second_ask_uses_the_saved_answer(tmp_path):
    app = counting_app({"output": "ok", "cost": 0.5, "steps": [{"tool": "t"}]})
    first, second = ask(app, tmp_path), ask(app, tmp_path)
    assert len(app.calls) == 1
    assert first == second and second.steps[0].tool == "t" and second.cost == 0.5


@pytest.mark.parametrize("change", [{"text": "hello"}, {"version": "v2"}, {"repeat": 1}])
def test_anything_that_could_change_the_answer_misses(tmp_path, change):
    app = counting_app()
    ask(app, tmp_path)
    ask(app, tmp_path, **change)
    assert len(app.calls) == 2


def test_checks_run_again_on_a_saved_answer(tmp_path):
    app = counting_app()
    assert ask(app, tmp_path).score == 1
    assert ask(app, tmp_path, value="something else").score == 0
    assert len(app.calls) == 1


def test_errors_are_never_saved(tmp_path):
    assert ask(counting_app(RuntimeError("down")), tmp_path).error
    assert ask(counting_app(), tmp_path).score == 1


def test_replay_never_calls_the_app(tmp_path):
    ask(counting_app(), tmp_path)
    app = counting_app()
    assert ask(app, tmp_path, replay=True).score == 1
    with pytest.raises(CacheMiss, match="new question"):
        ask(app, tmp_path, text="new question", replay=True)
    assert not app.calls


def test_repeats_are_saved_separately(tmp_path):
    app = counting_app()
    cache = AnswerCache(tmp_path, "s", "v1")
    run_suite(make_suite(repeats=3), app=app, cache=cache)
    run_suite(make_suite(repeats=3), app=app, cache=cache)
    assert len(app.calls) == 3


def test_cli_replay(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    app = tmp_path / "replayed_app.py"
    app.write_text("def f(x): return 'ok'\n")
    (tmp_path / "s.yaml").write_text(
        "name: s\ntarget: {python: 'replayed_app:f'}\n"
        "cases:\n  - {id: a, input: x, checks: [{type: contains, value: ok}]}\n"
    )
    record = ["run", "s.yaml", "--cache", "answers"]
    assert cli.main(record) == 2  # without a version, a changed app would replay old answers
    assert "--app-version" in capsys.readouterr().err
    assert cli.main([*record, "--app-version", "v1"]) == 0
    app.unlink()  # CI needs neither the app nor its keys
    assert cli.main([*record, "--app-version", "v1", "--replay"]) == 0
    assert cli.main([*record, "--app-version", "v2", "--replay"]) == 2


# --- HTML report -------------------------------------------------------------------
def test_html_shows_app_output_as_text():
    evil = "<script>alert(1)</script><img src=x onerror=alert(1)>"
    new = make_run([0] * 12, output=evil)
    new.cases[0].tags = ['"><script>tag</script>']
    page = html(new, compare(make_run([1] * 12), new, Gate()))
    assert "&lt;script&gt;alert(1)" in page
    assert "<script>alert" not in page and "<img" not in page and "<script>tag" not in page
    assert page.count("<script>") == 1  # only the report's own


def test_html_marks_each_case_for_the_filters():
    new = make_run([0, 1, 1] + [1] * 9)
    new.cases[0].tags = ["billing"]
    page = html(new, compare(make_run([1, 0, 1] + [1] * 9), new, Gate()))
    assert page.count('data-state="worse"') == 1
    assert page.count('data-state="better"') == 1
    assert page.count('data-state="same"') == 10
    assert '<option value="billing">' in page


def test_html_loads_nothing_from_outside():
    page = html(make_run([1] * 3))
    assert "http://" not in page and "https://" not in page and "default-src 'none'" in page


def test_cli_writes_html(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "run_suite", lambda *_, **__: make_run([1]))
    monkeypatch.setattr(Suite, "load", classmethod(lambda *_: make_suite()))
    out = tmp_path / "deep" / "report.html"
    code = cli.main(["run", "x", "--out", str(tmp_path / "o.json"), "--html", str(out)])
    assert code == 0 and "EvalGate" in out.read_text(encoding="utf-8")
