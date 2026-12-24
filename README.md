# EvalGate

**Tests your AI app on every pull request and blocks the change if its answers get worse.**

A prompt edit can fix one answer and quietly break ten others. EvalGate runs your test questions
against the new version, compares the scores with a saved baseline, posts a report, and fails the
build only when the drop is real and not random noise.

**Live demo:** https://evalgate.your-people.workers.dev (pick a bug and see if the gate blocks it)

## Result

I planted 10 bugs in a demo bot that is slightly random on purpose, then ran the gate 20 more times
on unchanged code.

| Measure | Result |
| --- | --- |
| Planted bugs blocked | **9 of 10** |
| False alarms on unchanged code, short test | **0 of 20** |
| False alarms on unchanged code, long test | **26 of 10,000** (0.26%) |

Repeat it yourself: `python benchmarks/gate_benchmark.py`, which saves the numbers to
`results/gate_benchmark.json`. The bot is small, offline and invented,
so this shows that the gate logic works. It does not predict results on your app.

**Why there are two false-alarm rows:** 20 runs are too few to see a rare mistake. This repo's own
first CI run was blocked although the bot had not changed. The long test
(`python benchmarks/false_alarms.py`) shows why: 25 of the 26 false alarms came from the one
`critical` case, which is asked only 3 times and fails if 2 answers are unlucky.

**The bug it missed:** the app crashed on long questions. Only 2 of 30 cases were long, so the score
fell 6.3% but the evidence was too thin to rule out noise. Marking one of those cases `critical`, or
adding more long questions, catches it.

## What a blocked change looks like

[![EvalGate's report on a pull request that cuts answers short](docs/blocked-pull-request.png)](https://github.com/patelhashilkumar/evalgate/pull/1)

In [this demo pull request](https://github.com/patelhashilkumar/evalgate/pull/1) all the unit tests
pass. Only EvalGate notices that the answers got worse.

## Try it

```bash
pip install -e ".[dev]"
evalgate run examples/library_bot/suite.yaml --out baseline.json
LIBRARY_BOT_BUG=cut_short evalgate run examples/library_bot/suite.yaml --baseline baseline.json
```

The second command exits with code 1 and shows which answers broke. On Windows PowerShell, set the
variable first with `$env:LIBRARY_BOT_BUG = "cut_short"`.

## Write a suite

```yaml
name: my-app
target:
  python: my_app.main:answer      # or  http: http://localhost:8000/ask
repeats: 3                        # AI answers vary, so ask more than once
gate:
  max_drop: 0.03                  # ignore drops smaller than 3 points
cases:
  - id: refund-window
    input: How long do I have to return an item?
    critical: true                # if this breaks, always fail
    checks:
      - {type: contains, value: "30 days"}
      - {type: judge, value: "The answer is polite and does not promise a refund"}
```

Your function takes a string. It returns a string, or `{"output": "...", "cost": 0.002}`.
An HTTP app receives `{"input": "..."}` and returns `{"output": "..."}`.

| Check | Passes when the answer |
| --- | --- |
| `contains` / `not_contains` | has all / none of the words |
| `regex` | matches a pattern |
| `json_fields` | is a JSON object with these fields |
| `refuses` | says it does not know |
| `max_latency_ms` | arrives in time |
| `judge` | meets a rule, according to an LLM |

## Use it in GitHub Actions

Commit a baseline made from your main branch, then add:

```yaml
permissions: {contents: read, pull-requests: write}
steps:
  - uses: actions/checkout@v7
  - uses: patelhashilkumar/evalgate@main
    with:
      suite: evals/suite.yaml
      baseline: evals/baseline.json
```

## How it decides

1. Each case is asked several times and gets an average score.
2. Old and new scores are compared case by case, not only as one total.
3. A bootstrap (resampling the cases 4,000 times) gives a likely range for the true change.
4. The build fails if the drop is larger than `max_drop` **and** the whole range is below zero.
5. A broken or deleted `critical` case always fails.

If the judge itself breaks, EvalGate stops with exit code 2. It never counts that as a bad answer.

## Can you trust the LLM judge?

Check it before you rely on it. Label some answers yourself in a CSV with the columns `rule`,
`question`, `answer` and `human` (`good` or `bad`), then run:

```bash
export EVALGATE_JUDGE_KEY=...  EVALGATE_JUDGE_MODEL=...
evalgate calibrate labels.csv
```

It prints agreement, Cohen's kappa (agreement corrected for luck) and every row where you disagree.
The judge uses Gemini's OpenAI-compatible endpoint; set `EVALGATE_JUDGE_URL` for another provider.

## Limits

- `timeout_s` applies to HTTP apps only. A Python function that hangs will hang the run.
- `refuses` looks for common English phrases. Use `regex` or `judge` for other languages.
- A failing check stops a merge only if your GitHub branch rules require it.
- With few cases, small problems look like noise. Use at least 30, and mark the vital ones critical.
- Python targets run your code directly, so only run suites you trust.

## Development

```bash
ruff check . && ruff format --check . && pytest
```

MIT licence.
