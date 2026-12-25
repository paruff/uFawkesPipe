# Plan: a failing check stops the release

**Traces to:** [#292](https://github.com/uFawkes/uFawkesPipe/issues/292). Found while planning its
work, and the first step of that plan.

## Problem

The generator gives `test` a `depends_on` when `lint` is on. One `depends_on` makes Woodpecker
start every step that has none
[at once](https://woodpecker-ci.org/docs/usage/workflow-syntax). So with both on, `build`, `push`,
`deploy` and `notify-obs` didn't wait for the checks. In a run whose test failed, the image was
pushed and uFawkesObs got a successful production deployment before the test had started
([run](https://github.com/uFawkes/uFawkesPipe/actions/runs/51828408892)).

The trial of the fix found a second fault. Woodpecker fills in `${...}` before the run, when
`CI_PIPELINE_STATUS` isn't set ([docs](https://woodpecker-ci.org/docs/usage/environment)). So
`${CI_PIPELINE_STATUS:-success}` always became `success`, and a failed run was reported as a
successful deployment. This repository's own `.woodpecker.yml` had the same line.

## Change

When any step has a `depends_on`, every step after the checks waits for the steps before it. The
checks still start together, so a contract with only checks generates the same file as before.

Woodpecker rejects a file in which a step waits for one that the event filters out. So two filters
change to match the steps around them:

- `deploy` runs on `manual` pipelines on `main` as well as `push`. `build` and `notify-obs` already
  did, and #292 asks for it.
- `image-scan` with `builder: cnb` runs only where that builder publishes an image. On a pull
  request it had no image to scan.

`notify-obs` reads the status without braces, so the shell fills it in when the step runs.

A repository picks this up when it regenerates its `.woodpecker.yml`.

## Verification Strategy

| Criterion | Evidence |
| --- | --- |
| Later steps wait for every check, in order | `TestStepOrder` in `tests/unit/test_generate_woodpecker_yml.py`, for both builders |
| Checks still start together | The same class |
| No step waits for one its event filters out | The same class, for `push`, `manual` and `pull_request` |
| A failed run is reported as `failed` | `test_status_is_read_when_the_step_runs`, and `test_status_is_not_hardcoded_success` for this repository's own pipeline |
| It holds in Woodpecker | A generated pipeline with a failing test, run by the Woodpecker CLI 3.20.1: nothing pushed, and the event says `failed` |
