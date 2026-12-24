"""Runs every case several times against the app under test."""

from __future__ import annotations

import importlib
import os
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import httpx

from .checks import run_check
from .judge import JudgeError
from .models import Attempt, Case, CaseResult, Run, Suite, Target

App = Callable[[str], object]


def load_app(target: Target, timeout_s: float) -> App:
    if target.python:
        module_name, _, func = target.python.partition(":")
        if not func:
            raise ValueError("python target must look like 'package.module:function'")
        if os.getcwd() not in sys.path:
            sys.path.insert(0, os.getcwd())
        return getattr(importlib.import_module(module_name), func)

    def call(text: str) -> object:
        response = httpx.post(target.http, json={"input": text}, timeout=timeout_s)
        response.raise_for_status()
        return response.json()

    return call


def _unpack(raw: object) -> tuple[str, float]:
    if isinstance(raw, dict):
        if "output" not in raw:
            raise ValueError("app returned a dict without an 'output' key")
        return str(raw["output"]), float(raw.get("cost", 0))
    return str(raw), 0.0


def run_once(app: App, case: Case, retries: int) -> Attempt:
    for attempt in range(retries + 1):
        start = time.perf_counter()
        try:
            output, cost = _unpack(app(case.input))
        except Exception as exc:  # the app is untrusted: any crash is a failed attempt
            if attempt < retries:
                time.sleep(0.05 * 2**attempt)
                continue
            return Attempt(error=f"{type(exc).__name__}: {exc}"[:300])
        latency = (time.perf_counter() - start) * 1000
        # JudgeError is deliberately not caught: a broken judge must stop the run,
        # not look like a bad answer from the app.
        checks = [run_check(c, case.input, output, latency) for c in case.checks]
        return Attempt(output=output, latency_ms=latency, cost=cost, checks=checks)
    raise AssertionError("unreachable")


def run_suite(suite: Suite, label: str = "", app: App | None = None) -> Run:
    app = app or load_app(suite.target, suite.timeout_s)
    with ThreadPoolExecutor(suite.workers) as pool:
        futures = [
            [pool.submit(run_once, app, case, suite.retries) for _ in range(suite.repeats)]
            for case in suite.cases
        ]
        results = [
            CaseResult(
                id=case.id,
                input=case.input,
                tags=case.tags,
                critical=case.critical,
                attempts=[f.result() for f in fs],
            )
            for case, fs in zip(suite.cases, futures, strict=True)
        ]
    return Run(suite=suite.name, label=label, cases=results)


__all__ = ["JudgeError", "load_app", "run_once", "run_suite"]
