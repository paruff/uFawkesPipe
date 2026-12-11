"""Opt-in gate options of the lint and preflight reusables, and check names (#327).

Step scripts are taken from the workflow files and run for real; the linters and
pre-commit are stubs that record how they were called.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(__file__).parents[2] / ".github" / "workflows"


def load(name):
    return yaml.safe_load((WORKFLOWS / name).read_text())


def step(workflow, job, name):
    steps = load(workflow)["jobs"][job]["steps"]
    return next(s for s in steps if s.get("name") == name)


def stub(directory, name):
    path = directory / name
    path.write_text(f'#!/bin/sh\necho "{name} $*" >> "$CALLS"\n')
    path.chmod(0o755)


def run(script, cwd, **env):
    return subprocess.run(
        ["bash", "-e", "-c", script],
        cwd=cwd,
        env={"PATH": os.environ["PATH"], **env},
        capture_output=True,
        text=True,
    )


def run_stubbed(tmp_path, script, **env):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("pip", "ruff", "black", "mypy", "pylint"):
        stub(bin_dir, name)
    calls = tmp_path / "calls"
    calls.write_text("")
    path = f"{bin_dir}:{os.environ['PATH']}"
    result = run(script, tmp_path, **env, PATH=path, CALLS=str(calls))
    return result, calls.read_text().splitlines()


def git(repo, *args):
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def commit(repo, path):
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(path)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", path, "--no-verify")
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-q")
    commit(path, "README.md")
    return path


# ── reusable-lint ──────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "formatter,expected",
    [
        ("black", "black --check --diff ."),
        ("ruff", "ruff format --check --diff ."),
    ],
)
def test_formatter_input_picks_the_format_check(tmp_path, formatter, expected):
    script = step("reusable-lint.yml", "python-lint", "Format check")["run"]
    result, calls = run_stubbed(tmp_path, script, FORMATTER=formatter)
    assert result.returncode == 0, result.stderr
    assert expected in calls


def test_unknown_formatter_fails(tmp_path):
    script = step("reusable-lint.yml", "python-lint", "Format check")["run"]
    result, _ = run_stubbed(tmp_path, script, FORMATTER="blakc")
    assert result.returncode != 0


@pytest.mark.parametrize("tool", ["mypy", "pylint"])
def test_type_and_pylint_steps_check_every_listed_path(tmp_path, tool):
    name = {"mypy": "Mypy", "pylint": "Pylint"}[tool]
    s = step("reusable-lint.yml", "python-lint", name)
    assert s["if"] == f"inputs.{tool}-paths != ''"
    result, calls = run_stubbed(tmp_path, s["run"], TARGETS="src\ntests lib\n")
    assert result.returncode == 0, result.stderr
    assert f"{tool} src tests lib" in calls


def test_lint_defaults_keep_todays_behaviour():
    inputs = load("reusable-lint.yml")[True]["workflow_call"]["inputs"]
    assert inputs["formatter"]["default"] == "black"
    for name in ("mypy-paths", "pylint-paths", "python-requirements"):
        assert inputs[name]["default"] == ""


def detect(repo, base, requirements="", **env):
    out = repo.parent / "out"
    out.write_text("")
    script = step("reusable-lint.yml", "detect-changes", "Detect languages")["run"]
    result = run(
        script,
        repo,
        BASE=base,
        REQUIREMENTS=requirements,
        GITHUB_OUTPUT=str(out),
        **env,
    )
    assert result.returncode == 0, result.stderr
    return dict(line.split("=") for line in out.read_text().split())


def test_detection_sees_every_commit_since_the_base(repo):
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, "app.py")
    commit(repo, "notes.md")
    out = detect(repo, base)
    assert out["python"] == "true"
    assert out["shell"] == "false"


@pytest.mark.parametrize("base", ["", "0" * 40])
def test_detection_without_a_base_lints_every_language(repo, base):
    # TypeScript needs a package.json at the root (see the #347 tests below).
    detected = detect(repo, base)
    assert {k: v for k, v in detected.items() if k != "typescript"} == {
        "python": "true",
        "shell": "true",
        "yaml": "true",
        "go": "true",
    }
    assert detected["typescript"] == "false"


@pytest.mark.parametrize(
    "path", ["types.pyi", "pyproject.toml", "mypy.ini", "requirements-dev.txt", "deps"]
)
def test_python_checks_run_when_their_configuration_changes(repo, path):
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, path)
    assert detect(repo, base, requirements="deps")["python"] == "true"


def test_javascript_without_package_json_skips_typescript(repo):
    """A .js file alone (an OpenCode plugin) is not an npm project (#347)."""
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, ".opencode/plugins/shift-left.js")
    assert detect(repo, base)["typescript"] == "false"


def test_javascript_with_package_json_lints_typescript(repo):
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, "package.json")
    commit(repo, "index.js")
    assert detect(repo, base)["typescript"] == "true"


def test_languages_input_wins_over_detection(repo):
    """An explicit list turns on exactly those languages."""
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, "index.js")
    assert detect(repo, base, LANGUAGES="python,shell") == {
        "python": "true",
        "shell": "true",
        "yaml": "false",
        "typescript": "false",
        "go": "false",
    }


def test_auto_detect_off_lints_nothing(repo):
    """auto-detect: false with no list lints nothing, rather than everything."""
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, "index.js")
    assert set(detect(repo, base, AUTO_DETECT="false").values()) == {"false"}


def test_unknown_language_fails_the_job(repo):
    """A typo in languages must fail, not silently lint nothing."""
    out = repo.parent / "out"
    out.write_text("")
    script = step("reusable-lint.yml", "detect-changes", "Detect languages")["run"]
    result = run(
        script,
        repo,
        BASE=git(repo, "rev-parse", "HEAD"),
        REQUIREMENTS="",
        GITHUB_OUTPUT=str(out),
        LANGUAGES="python,javascript",
    )
    assert result.returncode != 0
    assert "javascript" in result.stdout


def test_detection_has_history_and_every_event_base():
    steps = load("reusable-lint.yml")["jobs"]["detect-changes"]["steps"]
    checkout = next(
        s for s in steps if s.get("uses", "").startswith("actions/checkout@")
    )
    assert checkout["with"]["fetch-depth"] == 0
    base = step("reusable-lint.yml", "detect-changes", "Detect languages")["env"][
        "BASE"
    ]
    for source in ("pull_request.base.sha", "merge_group.base_sha", "event.before"):
        assert source in base
    s = step("reusable-preflight.yml", "preflight", "Work out which files to check")
    assert "merge_group.base_sha" in s["env"]["FROM_REF"]


@pytest.mark.parametrize(
    "results,passes",
    [
        ("success success skipped", True),
        ("success failure skipped", False),
        # A job that hits timeout-minutes reports cancelled, not failure.
        ("success cancelled skipped", False),
        ("cancelled skipped skipped", False),
    ],
)
def test_lint_summary(tmp_path, results, passes):
    s = step("reusable-lint.yml", "lint-summary", "Check all lint jobs")
    assert s["env"]["RESULTS"] == "${{ join(needs.*.result, ' ') }}"
    out = tmp_path / "out"
    result = run(s["run"], tmp_path, RESULTS=results, GITHUB_OUTPUT=str(out))
    assert (result.returncode == 0) is passes
    assert out.read_text().strip() == f"result={'pass' if passes else 'fail'}"


# ── reusable-preflight: changed-files mode ─────────────────────────────────


def scope(repo, mode, from_ref):
    out = repo.parent / "out"
    out.write_text("")
    script = step(
        "reusable-preflight.yml", "preflight", "Work out which files to check"
    )["run"]
    result = run(
        script,
        repo,
        SCOPE=mode,
        FROM_REF=from_ref,
        TO_REF="HEAD",
        GITHUB_OUTPUT=str(out),
    )
    return result, out.read_text().strip()


def test_scope_all_checks_every_file(repo):
    result, out = scope(repo, "all", git(repo, "rev-parse", "HEAD"))
    assert result.returncode == 0, result.stderr
    assert out == "args=--all-files"


def test_scope_changed_checks_the_range(repo):
    base = git(repo, "rev-parse", "HEAD")
    result, out = scope(repo, "changed", base)
    assert result.returncode == 0, result.stderr
    assert out == f"args=--from-ref {base} --to-ref HEAD"


@pytest.mark.parametrize("from_ref", ["", "0" * 40])
def test_scope_changed_without_a_base_checks_every_file(repo, from_ref):
    result, out = scope(repo, "changed", from_ref)
    assert result.returncode == 0, result.stderr
    assert out.endswith("args=--all-files")


def test_unknown_scope_fails(repo):
    result, _ = scope(repo, "chnaged", "")
    assert result.returncode != 0


@pytest.mark.parametrize("stage", ["pre-commit", "pre-push"])
def test_both_hook_stages_use_the_scope(stage):
    s = step(
        "reusable-preflight.yml", "preflight", f"Run pre-commit hooks ({stage} stage)"
    )
    assert "$RANGE_ARGS" in s["run"]
    assert "--all-files" not in s["run"]


# ── reusable-preflight: PR size ────────────────────────────────────────────

SIZE_RUNNER = """
const sc = JSON.parse(process.argv[3]);
const script = require("fs").readFileSync(process.argv[2], "utf8");
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const result = { failed: null };
const github = { rest: {
  pulls: { get: async () => ({ data: {
    additions: sc.lines, deletions: 0, labels: sc.labels.map((name) => ({ name })) } }) },
  issues: { listComments: async () => ({ data: [] }),
            createComment: async () => { throw new Error("read only token"); } },
} };
const core = { warning() {}, setFailed: (m) => { result.failed = String(m); } };
const context = { repo: { owner: "o", repo: "r" }, issue: { number: 1 } };
process.env.PR_SIZE_LIMIT = "400";
process.env.PR_SIZE_MODE = sc.mode;
console.log = () => {};
new AsyncFunction("github", "context", "core", script)(github, context, core)
  .then(() => process.stdout.write(JSON.stringify(result)));
"""


def pr_size(tmp_path, mode, lines, labels=()):
    script = step("reusable-preflight.yml", "preflight", "Check PR size")
    (tmp_path / "size.js").write_text(script["with"]["script"])
    (tmp_path / "run.js").write_text(SIZE_RUNNER)
    scenario = {"mode": mode, "lines": lines, "labels": list(labels)}
    out = subprocess.run(
        ["node", "run.js", "size.js", json.dumps(scenario)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out)["failed"]


needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="needs node")


@needs_node
@pytest.mark.parametrize(
    "mode,lines,labels,fails",
    [
        ("warn", 401, [], False),
        ("block", 400, [], False),
        ("block", 401, [], True),
        ("block", 401, ["large-pr-approved"], False),
        # A label anyone can add must not open the blocking gate unless the
        # caller turned emergency-bypass on (the whole step is then skipped).
        ("block", 401, ["emergency-bypass"], True),
        ("blocking", 1, [], True),
    ],
)
def test_pr_size_mode(tmp_path, mode, lines, labels, fails):
    assert (pr_size(tmp_path, mode, lines, labels) is not None) is fails


def test_pr_size_warns_by_default():
    inputs = load("reusable-preflight.yml")[True]["workflow_call"]["inputs"]
    assert inputs["pr-size-mode"]["default"] == "warn"
    assert inputs["pre-commit-scope"]["default"] == "all"


# ── Coverage comment ───────────────────────────────────────────────────────


def test_unit_tests_write_the_coverage_report():
    s = step("reusable-tests.yml", "unit-tests", "Run unit tests")
    assert "--cov-report=xml" in s["run"]


def test_coverage_comment_is_its_own_opt_in_reusable():
    # A write permission inside reusable-tests would break every existing caller.
    for job in load("reusable-tests.yml")["jobs"].values():
        assert "write" not in job.get("permissions", {}).values()
    job = load("reusable-coverage-comment.yml")["jobs"]["comment"]
    assert job["permissions"] == {"pull-requests": "write"}


COVERAGE_RUNNER = """
const sc = JSON.parse(process.argv[3]);
const script = require("fs").readFileSync(process.argv[2], "utf8");
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const result = { failed: null, created: null, updated: null };
const github = {
  paginate: async () => sc.comments,
  rest: { issues: {
    listComments() {},
    createComment: async (a) => { result.created = a.body; },
    updateComment: async (a) => { result.updated = a.body; },
  } },
};
const core = { warning() {}, setFailed: (m) => { result.failed = String(m); },
  summary: { addRaw() { return this; }, write: async () => {} } };
const context = { repo: { owner: "o", repo: "r" }, issue: { number: 1 } };
process.env.COVERAGE_FILE = "coverage.xml";
new AsyncFunction("github", "context", "core", "require", script)(
  github, context, core, require)
  .then(() => process.stdout.write(JSON.stringify(result)));
"""


def coverage(tmp_path, xml, comments=()):
    job = load("reusable-coverage-comment.yml")["jobs"]["comment"]
    script = next(s for s in job["steps"] if s.get("name") == "Comment coverage")
    (tmp_path / "cov.js").write_text(script["with"]["script"])
    (tmp_path / "run.js").write_text(COVERAGE_RUNNER)
    if xml is not None:
        (tmp_path / "coverage.xml").write_text(xml)
    out = subprocess.run(
        ["node", "run.js", "cov.js", json.dumps({"comments": list(comments)})],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out)


XML = '<?xml version="1.0" ?>\n<coverage version="7" line-rate="0.8768">\n</coverage>'


@needs_node
def test_coverage_comment_is_created_then_updated(tmp_path):
    first = coverage(tmp_path, XML)
    assert "87.7%" in first["created"]
    again = coverage(tmp_path, XML, [{"id": 5, "body": first["created"]}])
    assert again["created"] is None
    assert "87.7%" in again["updated"]


@needs_node
def test_coverage_comment_fails_on_a_report_with_no_rate(tmp_path):
    assert coverage(tmp_path, "<coverage/>")["failed"]


# ── Check names ────────────────────────────────────────────────────────────

MINOR = {"a", "an", "and", "of", "or", "the", "to"}


def test_reusable_job_names_follow_the_naming_rule():
    """Title Case, plain text (README, "Check names")."""
    bad = []
    for path in sorted(WORKFLOWS.glob("reusable-*.yml")):
        for key, job in load(path.name)["jobs"].items():
            name = job.get("name", "")
            words = name.split()
            ok = bool(words) and re.fullmatch(r"[A-Za-z0-9 ,&-]+", name)
            ok = ok and all(
                w[0].isupper() or w[0].isdigit() or w == "&" or (i and w in MINOR)
                for i, w in enumerate(words)
            )
            if not ok:
                bad.append(f"{path.name}:{key}: {name!r}")
    assert not bad, "\n".join(bad)
