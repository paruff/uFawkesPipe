# Plan: opt-in gate options for reusable-lint and reusable-preflight (#327)

Intent and spec: [issue #327](https://github.com/paruff/uFawkesPipe/issues/327).

New inputs default to today's behaviour: `formatter`, `mypy-paths`, `pylint-paths`,
`python-requirements`, `pr-size-mode`, `pre-commit-scope`. The coverage comment is its own reusable,
because a `pull-requests: write` job inside `reusable-tests` would break callers that do not grant it.
Reusable job names are Title Case plain text (README, "Check names"). Also fixed: `reusable-lint`
detected no changed files, so every linter was skipped.

## Verification Strategy

| Criterion | Evidence |
|---|---|
| Formatter input; unknown value fails | `tests/unit/test_reusable_gate_options.py` runs the step script with stub tools |
| Blocking PR size; label rules | same file runs the github-script body under node |
| Changed-files mode, falling back to all files | same file runs the step script in a temporary git repo |
| Naming rule applied | `test_reusable_job_names_follow_the_naming_rule` |
| mypy, pylint, coverage comment | same file; no live PR run until a release is called |
