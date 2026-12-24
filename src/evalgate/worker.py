"""Runs a Python app in separate processes, because a hung thread cannot be stopped but a hung
process can.

Each runner thread owns one process and reuses it for many questions. If the app hangs, only that
process is killed and the next question gets a fresh one. This module imports nothing heavy, so
starting a process stays quick.
"""

from __future__ import annotations

import importlib
import multiprocessing
import os
import sys
import threading
import time
from collections.abc import Callable
from typing import Any

START_LIMIT_S = 120  # importing the app may load a model, so it gets longer than an answer


class AppLoadError(RuntimeError):
    """The app could not be started at all. That is a setup problem, not a bad answer."""


class AppTimeout(RuntimeError):
    """The app did not answer in time."""


class AppError(RuntimeError):
    """The app raised an error or its process died."""


def import_app(spec: str) -> Callable[[str], object]:
    module_name, _, func = spec.partition(":")
    if not func:
        raise ValueError("python target must look like 'package.module:function'")
    if os.getcwd() not in sys.path:
        sys.path.insert(0, os.getcwd())
    return getattr(importlib.import_module(module_name), func)


def _serve(spec: str, conn: Any) -> None:
    """The process: import the app once, then answer questions until told to stop."""
    try:
        app = import_app(spec)
    except BaseException as exc:
        conn.send(("load_error", f"{type(exc).__name__}: {exc}", 0.0))
        return
    conn.send(("ready", None, 0.0))
    while True:
        try:
            text = conn.recv()
        except (EOFError, KeyboardInterrupt):  # the parent has gone
            return
        if text is None:
            return
        start = time.perf_counter()
        try:
            reply = ("ok", app(text), 0.0)
        except Exception as exc:
            reply = ("error", f"{type(exc).__name__}: {exc}", 0.0)
        reply = (*reply[:2], (time.perf_counter() - start) * 1000)
        try:
            conn.send(reply)
        except Exception as exc:  # the answer cannot be sent between processes
            conn.send(("error", f"app returned something unusable: {exc}", reply[2]))


class _Process:
    def __init__(self, spec: str) -> None:
        # "spawn" gives the same clean start on Windows, macOS and Linux.
        context = multiprocessing.get_context("spawn")
        self.conn, theirs = context.Pipe()
        self.process = context.Process(target=_serve, args=(spec, theirs))
        self.process.start()
        theirs.close()  # so that recv() notices when the process dies
        try:
            if not self.conn.poll(START_LIMIT_S):
                raise AppLoadError(f"{spec} did not start within {START_LIMIT_S} s")
            status, detail, _ = self.conn.recv()
        except EOFError:
            self.process.join(5)
            code = self.process.exitcode
            self.kill()
            raise AppLoadError(f"{spec} stopped while starting, exit code {code}") from None
        except AppLoadError:
            self.kill()
            raise
        if status == "load_error":
            self.kill()
            raise AppLoadError(f"cannot load {spec}: {detail}")

    def kill(self) -> None:
        self.process.kill()
        self.process.join()
        self.conn.close()


class PythonApp:
    """Call it like a function. `prepare` starts the process, so that is not timed as an answer."""

    def __init__(self, spec: str, timeout_s: float) -> None:
        self.spec, self.timeout_s = spec, timeout_s
        self._local = threading.local()
        self._all: set[_Process] = set()
        self._lock = threading.Lock()
        self._closed = False

    def prepare(self) -> None:
        if self._closed:
            raise AppLoadError("the run has already stopped")
        if getattr(self._local, "worker", None) is None:
            worker = _Process(self.spec)
            self._local.worker = worker
            with self._lock:
                self._all.add(worker)
                closed = self._closed
            if closed:  # close() ran while this process was starting
                self._discard()
                raise AppLoadError("the run has already stopped")

    def _discard(self) -> None:
        worker, self._local.worker = self._local.worker, None
        with self._lock:
            self._all.discard(worker)
        worker.kill()

    def __call__(self, text: str) -> tuple[object, float]:
        """Returns the app's answer and how long the app itself took, in milliseconds."""
        self.prepare()
        worker = self._local.worker
        try:
            worker.conn.send(text)
            if not worker.conn.poll(self.timeout_s):
                self._discard()
                raise AppTimeout(f"no answer within {self.timeout_s:g} s, so it was stopped")
            status, value, latency = worker.conn.recv()
        except (EOFError, OSError):
            worker.process.join(5)
            code = worker.process.exitcode
            self._discard()
            raise AppError(f"the app's process stopped, exit code {code}") from None
        if status == "error":
            raise AppError(value)
        return value, latency

    def close(self) -> None:
        with self._lock:
            self._closed = True
            workers = list(self._all)
        for worker in workers:
            worker.process.kill()  # a thread waiting on this process now sees that it ended
