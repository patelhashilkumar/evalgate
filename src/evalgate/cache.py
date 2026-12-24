"""Saves the app's answers, so CI can replay them without keys, cost or waiting.

An answer is found again only if the suite, the app version, the question and the repeat number all
match. Checks always run again on the saved answer. Errors are never saved.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .models import Attempt


class CacheMiss(RuntimeError):
    """Replay was asked for, but this answer was never recorded. The run must stop."""


class AnswerCache:
    def __init__(self, folder: str | Path, suite: str, version: str, replay: bool = False) -> None:
        self.folder, self.suite, self.version = Path(folder), suite, version
        self.replay = replay

    def _path(self, question: str, repeat: int) -> Path:
        key = json.dumps([self.suite, self.version, question, repeat])
        return self.folder / f"{hashlib.sha256(key.encode()).hexdigest()[:32]}.json"

    def get(self, question: str, repeat: int) -> Attempt | None:
        path = self._path(question, repeat)
        if path.exists():
            return Attempt.model_validate_json(path.read_text(encoding="utf-8"))
        if self.replay:
            raise CacheMiss(
                f"no saved answer for app version '{self.version}', repeat {repeat + 1}, "
                f"question {question[:80]!r}. Record it by running without --replay."
            )
        return None

    def put(self, question: str, repeat: int, attempt: Attempt) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        text = attempt.model_dump_json(exclude={"checks", "error"}, indent=1)
        self._path(question, repeat).write_text(text, encoding="utf-8", newline="\n")
