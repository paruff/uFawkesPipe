"""Behaviour of reusable-terraform.yml: change detection and per-module validate (#324)."""

import os
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOW = (
    Path(__file__).parents[2] / ".github" / "workflows" / "reusable-terraform.yml"
)


def job():
    return yaml.safe_load(WORKFLOW.read_text())["jobs"]["terraform"]


def step(name):
    return next(s for s in job()["steps"] if s.get("name") == name)


def run(script, cwd, **env):
    return subprocess.run(
        ["bash", "-eo", "pipefail", "-c", script],
        cwd=cwd,
        env={"PATH": os.environ["PATH"], **env},
        capture_output=True,
        text=True,
    )


def git(repo, *args):
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def commit(repo, path):
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(f"# {path}\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", path, "--no-verify")
    return git(repo, "rev-parse", "HEAD")


def detect(repo, base, changed_only="true", extra_paths=""):
    out = repo.parent / "out"
    out.write_text("")
    result = run(
        step("Detect Terraform changes")["run"],
        repo,
        BASE=base,
        CHANGED_ONLY=changed_only,
        EXTRA_PATHS=extra_paths,
        GITHUB_OUTPUT=str(out),
    )
    assert result.returncode == 0, result.stderr
    return out.read_text().strip()


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-q")
    commit(path, "README.md")
    return path


@pytest.mark.parametrize(
    "path",
    [
        "infra/main.tf",
        "infra/env/dev.tfvars",
        "infra/main.tf.json",
        "infra/tests/a.tftest.hcl",
        "infra/tests/a.tfmock.hcl",
        "infra/.terraform.lock.hcl",
        ".tflint.hcl",
        "infra/módulo/main.tf",
    ],
)
def test_terraform_file_change_runs_the_checks(repo, path):
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, path)
    assert detect(repo, base) == "terraform=true"


def test_other_changes_skip_the_checks(repo):
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, "docs/terraform.md")
    assert detect(repo, base) == "terraform=false"


def test_deleted_terraform_file_runs_the_checks(repo):
    base = commit(repo, "infra/main.tf")
    git(repo, "rm", "-q", "infra/main.tf")
    git(repo, "commit", "-qm", "rm", "--no-verify")
    assert detect(repo, base) == "terraform=true"


# No base (dispatch, schedule), a new branch, or a base lost to a force push.
@pytest.mark.parametrize("base", ["", "0" * 40, "1" * 40])
def test_unknown_base_runs_the_checks(repo, base):
    assert detect(repo, base) == "terraform=true"


def test_changed_only_false_always_runs(repo):
    base = git(repo, "rev-parse", "HEAD")
    assert detect(repo, base, changed_only="false") == "terraform=true"


@pytest.mark.parametrize(
    "path", ["infra/values.yaml", "infra/m/policies/a.json", "ci/tf.yml"]
)
def test_extra_paths_run_the_checks(repo, path):
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, path)
    assert detect(repo, base) == "terraform=false"
    # One pathspec per line; the shell must not expand the globs itself.
    assert detect(repo, base, extra_paths="infra/**\nci/*.yml\n") == "terraform=true"


def validate(tmp_path, files, fail_in="never"):
    for name in files:
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "log"
    log.write_text("")
    stub = bin_dir / "terraform"
    stub.write_text(
        '#!/bin/sh\necho "$@" >> "$LOG"\n'
        'case "$*" in *"$FAIL_IN"*validate*) exit 1 ;; esac\n'
    )
    stub.chmod(0o755)
    result = run(
        step("Terraform init and validate (per module)")["run"],
        tmp_path,
        PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        LOG=str(log),
        FAIL_IN=fail_in,
    )
    return result, log.read_text().splitlines()


def test_validates_each_module_directory_once(tmp_path):
    result, calls = validate(
        tmp_path,
        ["a/main.tf", "a/vars.tf", "b c/main.tf", "a/.terraform/modules/x/main.tf"],
    )
    assert result.returncode == 0, result.stderr
    assert calls == [
        "-chdir=./a init -backend=false -input=false -no-color",
        "-chdir=./a validate -no-color",
        "-chdir=./b c init -backend=false -input=false -no-color",
        "-chdir=./b c validate -no-color",
    ]


def test_validates_a_json_only_module(tmp_path):
    result, calls = validate(tmp_path, ["j/main.tf.json"])
    assert result.returncode == 0, result.stderr
    assert "-chdir=./j validate -no-color" in calls


def test_checkout_leaves_no_token_behind():
    assert step("Checkout code")["with"]["persist-credentials"] is False


def test_failing_module_fails_the_step(tmp_path):
    result, _ = validate(tmp_path, ["a/main.tf", "b/main.tf"], fail_in="./a")
    assert result.returncode != 0


def test_no_terraform_under_the_root_fails(tmp_path):
    result, calls = validate(tmp_path, ["README.md"])
    assert result.returncode != 0
    assert calls == []


def test_one_job_always_reports_and_only_its_steps_skip():
    terraform = job()
    assert "if" not in terraform
    assert terraform["timeout-minutes"] == "${{ inputs.timeout-minutes }}"
    steps = terraform["steps"]
    assert steps[0]["name"] == "job-start"
    assert steps[-1]["name"] == "job-finish"
    assert steps[-1]["if"] == "always()"
    names = [s["name"] for s in steps]
    gated = steps[names.index("Detect Terraform changes") + 1 : -1]
    assert gated
    for s in gated:
        assert s["if"] == "steps.changes.outputs.terraform == 'true'", s["name"]
