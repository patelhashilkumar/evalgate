"""The README may only quote numbers that the benchmark script really produced."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks"))

import gate_benchmark  # noqa: E402


def test_benchmark_saves_the_numbers_the_readme_quotes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # must work from any folder
    monkeypatch.setenv("LIBRARY_BOT_BUG", "")  # restored after the test
    out = tmp_path / "results" / "gate.json"
    gate_benchmark.main(out)
    fresh = json.loads(out.read_text(encoding="utf-8"))
    saved = json.loads((ROOT / "results/gate_benchmark.json").read_text(encoding="utf-8"))
    assert fresh == saved

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"**{fresh['bugs_blocked']} of {fresh['bugs_planted']}**" in readme
    assert f"**{fresh['false_alarms']} of {fresh['unchanged_runs']}**" in readme


def test_false_alarm_rate_is_quoted_honestly():
    data = json.loads((ROOT / "results/false_alarms.json").read_text(encoding="utf-8"))
    claim = f"{data['false_alarms']} of {data['unchanged_runs']:,}"
    for page in ("README.md", "site/index.html"):
        assert claim in (ROOT / page).read_text(encoding="utf-8"), page
