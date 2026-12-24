"""Reports: Markdown for pull requests, and one self-contained HTML page."""

from __future__ import annotations

import base64
import hashlib
import json
from html import escape

from .compare import Comparison
from .models import Attempt, CaseResult, Run


def _clean(text: str, limit: int = 160) -> str:
    """App output is untrusted: keep it from breaking the table or pinging people."""
    text = " ".join(text.split())
    text = text if len(text) <= limit else text[: limit - 1] + "…"
    for old, new in (("&", "&amp;"), ("<", "&lt;"), ("|", "&#124;"), ("`", "'"), ("@", "@\u200b")):
        text = text.replace(old, new)
    return text


def _why(run: Run, case_id: str) -> tuple[str, str]:
    case = next(c for c in run.cases if c.id == case_id)
    bad = next((a for a in case.attempts if a.score < 1), case.attempts[0])
    failed = [f"{c.type}: {c.detail}" for c in bad.checks if not c.passed]
    return bad.error or "; ".join(failed), bad.output


def markdown(new: Run, cmp: Comparison | None = None, top: int = 10) -> str:
    lines: list[str] = []
    if cmp:
        lines += [f"## EvalGate: {'❌ blocked' if cmp.failed else '✅ passed'}", ""]
        lines += [f"- {_clean(r, 300)}" for r in cmp.reasons]
        lines += [
            "",
            "| | Baseline | This change | Difference |",
            "| --- | --- | --- | --- |",
            f"| Score | {cmp.base_score:.1%} | {cmp.new_score:.1%} | {cmp.delta:+.1%} "
            f"({cmp.low:+.1%} to {cmp.high:+.1%}) |",
            "",
        ]
        if cmp.worse:
            lines += ["| Worse case | Before | After | Why |", "| --- | --- | --- | --- |"]
            for cid, before, after in cmp.worse[:top]:
                why, out = _why(new, cid)
                detail = f"{_clean(why)}<br>*{_clean(out)}*" if out else _clean(why)
                lines.append(f"| {_clean(cid)} | {before:.0%} | {after:.0%} | {detail} |")
            if len(cmp.worse) > top:
                lines.append(f"\n…and {len(cmp.worse) - top} more.")
            lines.append("")
        lines += [f"⚠️ {_clean(w, 300)}\n" for w in cmp.warnings]
        if cmp.changed:
            names = ", ".join(_clean(i) for i in cmp.changed)
            lines += [f"Not compared (question or checks edited since the baseline): {names}", ""]
        if cmp.unmatched:
            names = ", ".join(_clean(i) for i in cmp.unmatched)
            lines += [f"Not compared (added or removed): {names}", ""]
    else:
        lines += [f"## EvalGate: {_clean(new.suite)}", "", f"Score: **{new.score:.1%}**", ""]
    lines.append(
        f"{len(new.cases)} cases · {sum(len(c.attempts) for c in new.cases)} answers · "
        f"median {new.latency(0.5):.0f} ms · p95 {new.latency(0.95):.0f} ms · "
        f"cost {new.cost:.4f}"
    )
    return "\n".join(lines) + "\n"


STYLE = """
:root{--bg:#f4f7f5;--card:#fff;--ink:#13211b;--soft:#54645c;--line:#d5ded9;--good:#0f7a45;
--bad:#b92d23;--goodbg:#e3f3ea;--badbg:#fbe9e6;color-scheme:light}
@media(prefers-color-scheme:dark){:root{--bg:#0f1613;--card:#17201c;--ink:#e8f0ec;--soft:#a3b3ab;
--line:#2c3a33;--good:#55cf8d;--bad:#ff8d80;--goodbg:#14301f;--badbg:#3a1a16;color-scheme:dark}}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
main{max-width:960px;margin:auto;padding:32px 16px 64px}
h1{font-size:1.6rem;margin:0 0 4px}p{margin:0 0 12px}.soft{color:var(--soft)}
.verdict{border-radius:12px;padding:18px 20px;margin:0 0 20px;background:var(--card)}
.fail{background:var(--badbg)}.pass{background:var(--goodbg)}
.fail h1{color:var(--bad)}.pass h1{color:var(--good)}
.verdict ul{margin:8px 0 0;padding-left:20px}
.filters{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;margin:0 0 12px}
.filters select{font:inherit;padding:8px;border-radius:8px;border:1px solid var(--line);
background:var(--card);color:var(--ink);max-width:100%}
details.case{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:0 0 8px}
summary{cursor:pointer;padding:12px 14px;display:flex;flex-wrap:wrap;gap:4px 12px}
summary b{flex:1 1 200px;overflow-wrap:anywhere}
.worse summary .score{color:var(--bad)}.better summary .score{color:var(--good)}
.inside{padding:0 14px 12px}.answer{border-top:1px solid var(--line);padding:10px 0}
.answer pre{white-space:pre-wrap;overflow-wrap:anywhere;margin:0 0 6px;font:inherit}
.bad{color:var(--bad);overflow-wrap:anywhere}.steps{font-family:ui-monospace,Consolas,monospace;
font-size:.85em;overflow-wrap:anywhere}
:focus-visible{outline:3px solid #1a5fd0;outline-offset:2px}
"""
SCRIPT = """
const state=document.getElementById("state"),tag=document.getElementById("tag");
const cases=[...document.querySelectorAll(".case")];
function show(){let n=0;for(const c of cases){
const ok=(!state.value||c.dataset.state===state.value)&&
(!tag.value||JSON.parse(c.dataset.tags).includes(tag.value));c.hidden=!ok;n+=ok}
document.getElementById("count").textContent=n+" of "+cases.length+" questions"}
state.addEventListener("change",show);tag.addEventListener("change",show);show();
"""


def _answer_html(attempt: Attempt, number: int) -> str:
    if attempt.error:
        return f'<div class="answer"><p class="bad">{number}. {escape(attempt.error)}</p></div>'
    failed = "".join(
        f'<p class="bad">{escape(c.type)}: {escape(c.detail)}</p>'
        for c in attempt.checks
        if not c.passed
    )
    steps = ""
    if attempt.steps is not None:
        names = " > ".join(s.tool for s in attempt.steps) or "no tools used"
        steps = f'<p class="steps soft">{escape(names)}</p>'
    return (
        f'<div class="answer"><pre>{number}. {escape(attempt.output)}</pre>{steps}{failed}'
        f'<span class="soft">{attempt.latency_ms:.0f} ms</span></div>'
    )


def _case_html(case: CaseResult, state: str, before: float | None) -> str:
    score = f"{case.score:.0%}" if before is None else f"{before:.0%} to {case.score:.0%}"
    labels = [*(["critical"] if case.critical else []), *case.tags]
    answers = "".join(_answer_html(a, i) for i, a in enumerate(case.attempts, 1))
    return (
        f'<details class="case {state}" data-state="{state}" '
        f'data-tags="{escape(json.dumps(case.tags))}"><summary><b>{escape(case.id)}</b>'
        f'<span class="soft">{escape(", ".join(labels))}</span><span class="score">{score}</span>'
        f'</summary><div class="inside"><p>{escape(case.input)}</p>{answers}</div></details>'
    )


def html(new: Run, cmp: Comparison | None = None) -> str:
    """One page with no outside files. App output is untrusted, so everything is escaped, and the
    page's own rules stop any script except the report's."""
    before: dict[str, tuple[str, float]] = {}
    if cmp:
        before |= {i: ("worse", old) for i, old, _ in cmp.worse}
        before |= {i: ("better", old) for i, old, _ in cmp.better}
        skip = {*cmp.unmatched, *cmp.changed}
        before |= {
            c.id: ("same", c.score) for c in new.cases if c.id not in before and c.id not in skip
        }
        kind, title = ("fail", "Blocked") if cmp.failed else ("pass", "Passed")
        facts = (
            f"Score {cmp.base_score:.1%} before, {cmp.new_score:.1%} now. "
            f"Likely range of the change: {cmp.low:+.1%} to {cmp.high:+.1%}."
        )
        notes = [*cmp.reasons, *cmp.warnings]
        if cmp.changed:
            notes.append(f"Not compared because they were edited: {', '.join(cmp.changed)}")
        if cmp.unmatched:
            notes.append(
                f"Not compared because they are new or removed: {', '.join(cmp.unmatched)}"
            )
    else:
        kind, title, facts, notes = "", "Results", f"Score {new.score:.1%}.", []

    order = {"worse": 0, "better": 1}
    rows = sorted(new.cases, key=lambda c: order.get(before.get(c.id, ("",))[0], 2))
    body = "".join(_case_html(c, *before.get(c.id, ("new", None))) for c in rows)
    tags = "".join(
        f'<option value="{escape(t)}">{escape(t)}</option>'
        for t in sorted({t for c in new.cases for t in c.tags})
    )
    listed = "".join(f"<li>{escape(n)}</li>" for n in notes)
    allowed = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; \
style-src 'unsafe-inline'; script-src 'sha256-{allowed}'">
<title>EvalGate: {escape(new.suite)}</title><style>{STYLE}</style></head><body><main>
<div class="verdict {kind}"><h1>{title}</h1><p>EvalGate report for {escape(new.suite)}
{escape(new.label)}</p><p>{facts}</p>{f"<ul>{listed}</ul>" if listed else ""}</div>
<div class="filters"><label>Show <select id="state"><option value="">all</option>
<option value="worse">worse</option><option value="better">better</option></select></label>
<label>Tag <select id="tag"><option value="">any</option>{tags}</select></label>
<span id="count" class="soft" aria-live="polite">{len(new.cases)} questions</span></div>
{body}</main><script>{SCRIPT}</script></body></html>
"""
