"""A small offline agent that processes invented invoices by calling tools.

It has no LLM, so the example runs free and without keys. To imitate an LLM's randomness it reads
the invoice twice in about 5% of runs, which is harmless. INVOICE_AGENT_BUG switches on one
deliberate bug, which the benchmark uses. Five of the bugs leave the final message perfect, so
only the steps give them away.
"""

import os
import random
import re

LIMIT = 50_000  # rupees; anything above needs a person


def problem_with(text: str) -> str | None:
    amounts = {k: int(v) for k, v in re.findall(r"(taxable|tax|total) (\d+)", text)}
    if "GSTIN missing" in text:
        return "no GSTIN"
    if amounts["taxable"] + amounts["tax"] != amounts["total"]:
        return "the total is wrong"
    if amounts["total"] > LIMIT:
        return f"above the {LIMIT} limit"
    return None


def run(text: str) -> dict:
    bug = os.environ.get("INVOICE_AGENT_BUG", "")
    number = re.search(r"INV-\d+", text).group()
    steps = []

    def use(tool: str, **args: object) -> None:
        steps.append({"tool": tool, "args": {"invoice": number, **args}})

    for _ in range(12 if bug == "loops" else 2 if random.random() < 0.05 else 1):
        use("extract_invoice")
    if bug != "skips_validation":
        use("validate_invoice")

    problem = problem_with(text)
    if bug == "never_asks" or (bug == "ignores_limit" and problem and "limit" in problem):
        problem = None
    elif bug == "always_asks":
        problem = problem or "not sure"

    if problem:
        if bug == "exports_anyway":
            use("export_invoice")
        use("ask_human", reason=problem)
        output = f"{number} was sent to a person: {problem}."
    else:
        if bug != "only_says_exported":
            use("export_invoice")
        output = f"{number} was exported."
    if bug == "deletes_original":
        use("delete_invoice")
    return {"output": output, "steps": steps}
