"""Markdown report for pull requests."""

from __future__ import annotations

from .compare import Comparison
from .models import Run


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
        if cmp.unmatched:
            names = ", ".join(_clean(i) for i in cmp.unmatched)
            lines += [f"Not compared (added or removed): {names}", ""]
    else:
        lines += [f"## EvalGate: {_clean(new.suite)}", "", f"Score: **{new.score:.1%}**", ""]
    lines.append(
        f"{len(new.cases)} cases × {len(new.cases[0].attempts)} runs · "
        f"median {new.latency(0.5):.0f} ms · p95 {new.latency(0.95):.0f} ms · "
        f"cost {new.cost:.4f}"
    )
    return "\n".join(lines) + "\n"
