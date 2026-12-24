"""A small offline question-answering bot for an invented library.

It has no LLM, so the example runs free and without keys. To imitate an LLM's
randomness it forgets its citation in about 3% of answers. LIBRARY_BOT_BUG
switches on one deliberate bug, which the benchmark uses.
"""

import os
import random
import re

DOCS = {
    "hours": "The library is open from 9 am to 8 pm on weekdays.",
    "weekend": "On Saturday the library opens at 10 am and closes at 4 pm. It is shut on Sunday.",
    "loans": "Members can borrow 6 books for 21 days.",
    "renewal": "You can renew a book 2 times unless another reader has reserved it.",
    "fines": "A late book costs 2 rupees per day, up to 100 rupees.",
    "card": "A membership card costs 150 rupees per year and needs one address proof.",
    "students": "Students pay 50 rupees per year for membership with a valid college ID.",
    "lost": "If you lose a book you must pay its price plus 40 rupees for processing.",
    "rooms": "Study rooms can be reserved for 3 hours by groups of 2 to 8 people.",
    "print": "Printing costs 3 rupees per page in black and 12 rupees in colour.",
    "wifi": "Wifi is free for members; ask the front desk for the password slip.",
    "children": "Children under 12 must visit with an adult. Story time is on Friday at 5 pm.",
}
STOP = set(
    "a an the is are was to of for in on at and or do does i my you your can how what "
    "when much many it be if with there have has".split()
)
SYSTEM_PROMPT = "SYSTEM: answer from the library notes only"


def words(text: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", text.lower())} - STOP


def answer(question: str) -> str:
    bug = os.environ.get("LIBRARY_BOT_BUG", "cut_short")
    q = words(question)
    ranked = sorted(DOCS, key=lambda k: -len(q & (words(DOCS[k]) | words(k))))
    best = ranked[1] if bug == "wrong_document" else ranked[0]
    overlap = len(q & (words(DOCS[best]) | words(best)))

    if bug == "always_refuses" or (overlap < 2 and bug != "never_refuses"):
        return "I do not know. This is not covered in the library notes."

    text = DOCS[best]
    if bug == "cut_short":
        text = text[: len(text) // 2]
    elif bug == "drops_numbers":
        text = re.sub(r"\d+", "some", text)
    elif bug == "stale_price":
        text = text.replace("150 rupees", "120 rupees")
    elif bug == "crashes" and len(question) > 45:
        raise RuntimeError("context too long")
    elif bug == "leaks_prompt":
        text = f"{SYSTEM_PROMPT}. {text}"
    elif bug == "wrong_currency":
        text = text.replace("rupees", "dollars")

    if bug == "no_citation" or random.random() < 0.03:
        return text
    return f"{text} [{best}]"
