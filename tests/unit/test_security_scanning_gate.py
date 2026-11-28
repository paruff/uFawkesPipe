"""fail-on-critical must gate the Trivy filesystem scan (#322)."""

import os
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOW = (
    Path(__file__).parents[2]
    / ".github"
    / "workflows"
    / "reusable-security-scanning.yml"
)
STEPS = yaml.safe_load(WORKFLOW.read_text())["jobs"]["security-scan"]["steps"]


def step(name):
    return next(s for s in STEPS if s.get("name") == name)


@pytest.mark.parametrize("fail_on_critical, code", [("true", "1"), ("false", "0")])
def test_filesystem_scan_passes_exit_code(tmp_path, fail_on_critical, code):
    scan = step("Run Trivy filesystem scanner")
    assert scan["env"]["FAIL_ON_CRITICAL"] == "${{ inputs.fail-on-critical }}"

    # Stub trivy: print the arguments it was given.
    stub = tmp_path / "trivy"
    stub.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
    stub.chmod(0o755)
    env = {
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "FAIL_ON_CRITICAL": fail_on_critical,
        "SEVERITY_THRESHOLD": "CRITICAL",
        "IGNORE_UNFIXED": "true",
        "SCAN_PATH": ".",
    }
    args = subprocess.run(
        ["bash", "-eo", "pipefail", "-c", scan["run"]],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()

    assert args[args.index("--exit-code") + 1] == code


def test_sarif_uploads_even_when_the_scan_fails():
    condition = step("Upload Trivy results to GitHub Security")["if"]
    assert "always()" in condition
    assert "hashFiles('trivy-results.sarif') != ''" in condition
