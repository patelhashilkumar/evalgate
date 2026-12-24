"""Runs every case several times against the app under test."""

from __future__ import annotations

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import httpx

from .cache import AnswerCache
from .checks import run_check
from .judge import JudgeError
from .models import Attempt, Case, CaseResult, Run, Step, Suite, Target
from .otel import steps_from_trace
from .worker import AppError, AppLoadError, AppTimeout, PythonApp

App = Callable[[str], object]

# A critical case that looks broken is asked this many times more often before it can block.
# With 3 repeats, 2 unlucky answers used to be enough to fail a healthy app.
SECOND_LOOK = 2


def load_app(target: Target, timeout_s: float) -> App:
    if target.python:
        return PythonApp(target.python, timeout_s)

    def call(text: str) -> object:
        response = httpx.post(target.http, json={"input": text}, timeout=timeout_s)
        response.raise_for_status()
        return response.json()

    return call


def _unpack(raw: object) -> tuple[str, float, list[Step] | None]:
    if isinstance(raw, dict):
        if "output" not in raw:
            raise ValueError("app returned a dict without an 'output' key")
        steps = raw.get("steps")
        if steps is not None:
            try:
                steps = [Step.model_validate(s) for s in steps]
            except (TypeError, ValueError):
                raise ValueError("'steps' must be a list of {'tool': str, 'args': dict}") from None
        elif raw.get("trace") is not None:
            steps = steps_from_trace(raw["trace"])
        return str(raw["output"]), float(raw.get("cost", 0)), steps
    return str(raw), 0.0, None


def _grade(case: Case, answer: Attempt) -> Attempt:
    # JudgeError is deliberately not caught: a broken judge must stop the run,
    # not look like a bad answer from the app.
    answer.checks = [
        run_check(c, case.input, answer.output, answer.latency_ms, answer.steps)
        for c in case.checks
    ]
    return answer


def run_once(
    app: App | None, case: Case, retries: int, cache: AnswerCache | None = None, repeat: int = 0
) -> Attempt:
    if cache and (saved := cache.get(case.input, repeat)):
        return _grade(case, saved)
    for attempt in range(retries + 1):
        if isinstance(app, PythonApp):
            app.prepare()  # AppLoadError stops the run: the app never got to answer
        start = time.perf_counter()
        try:
            raw = app(case.input)
            latency = (time.perf_counter() - start) * 1000
            if isinstance(app, PythonApp):
                raw, latency = raw
            output, cost, steps = _unpack(raw)
        except AppTimeout as exc:  # asking a hung app again would only multiply the wait
            return Attempt(error=str(exc))
        except Exception as exc:  # the app is untrusted: any crash is a failed attempt
            if attempt < retries:
                time.sleep(0.05 * 2**attempt)
                continue
            name = "" if isinstance(exc, AppError) else f"{type(exc).__name__}: "
            return Attempt(error=f"{name}{exc}"[:300])
        answer = Attempt(output=output, steps=steps, latency_ms=latency, cost=cost)
        if cache:
            cache.put(case.input, repeat, answer)
        return _grade(case, answer)
    raise AssertionError("unreachable")


def run_suite(
    suite: Suite, label: str = "", app: App | None = None, cache: AnswerCache | None = None
) -> Run:
    """Pass `app` to call a function in this process: simpler, but a hang cannot be stopped."""
    if app is None and not (cache and cache.replay):
        app = load_app(suite.target, suite.timeout_s)
    pool = ThreadPoolExecutor(suite.workers)

    def ask(cases: list[CaseResult], times: int) -> None:
        by_id = {case.id: case for case in suite.cases}
        jobs = [
            (result, pool.submit(run_once, app, by_id[result.id], suite.retries, cache, repeat))
            for result in cases
            for repeat in range(len(result.attempts), len(result.attempts) + times)
        ]
        for result, future in jobs:
            result.attempts.append(future.result())

    try:
        results = [
            CaseResult(
                id=case.id,
                input=case.input,
                tags=case.tags,
                critical=case.critical,
                fingerprint=case.fingerprint(),
                attempts=[],
            )
            for case in suite.cases
        ]
        ask(results, suite.repeats)
        ask([r for r in results if r.critical and r.pass_rate <= 0.5], suite.repeats * SECOND_LOOK)
    finally:
        # Stop the processes first, so that no thread keeps waiting for a hung app.
        pool.shutdown(wait=False, cancel_futures=True)
        if isinstance(app, PythonApp):
            app.close()
        pool.shutdown(wait=True)
    return Run(suite=suite.name, label=label, cases=results)


__all__ = ["AppLoadError", "JudgeError", "load_app", "run_once", "run_suite"]
