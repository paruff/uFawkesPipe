"""Behaviour of reusable-security-scanning.yml: the gate (#322) and scan selection (#323)."""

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


def run_types(tmp_path, scan_type):
    out = tmp_path / "out"
    out.touch()
    result = subprocess.run(
        ["bash", "-eo", "pipefail", "-c", step("Select scan types")["run"]],
        env={
            "PATH": os.environ["PATH"],
            "SCAN_TYPE": scan_type,
            "GITHUB_OUTPUT": str(out),
        },
        capture_output=True,
        text=True,
    )
    selected = {
        k
        for k, v in (line.split("=") for line in out.read_text().split())
        if v == "true"
    }
    return result.returncode, selected


@pytest.mark.parametrize(
    "scan_type, selected",
    [
        ("all", {"secrets", "vulnerabilities", "dependencies"}),
        ("secrets", {"secrets"}),
        ("secrets,vulnerabilities", {"secrets", "vulnerabilities"}),
        ("vulnerabilities, container", {"vulnerabilities", "container"}),
        ("all,container", {"secrets", "vulnerabilities", "dependencies", "container"}),
        # The `==` conditions this replaced ignored case.
        ("Secrets,CONTAINER", {"secrets", "container"}),
    ],
)
def test_scan_type_accepts_a_list(tmp_path, scan_type, selected):
    assert run_types(tmp_path, scan_type) == (0, selected)


# A typo must not turn the job into a green run that scanned nothing.
@pytest.mark.parametrize(
    "scan_type", ["", " , ", "vulnerability", "secrets,bogus", "*"]
)
def test_unknown_or_empty_scan_type_fails(tmp_path, scan_type):
    assert run_types(tmp_path, scan_type)[0] != 0


def test_steps_gate_on_the_selected_types_not_the_raw_input():
    assert not [s["name"] for s in STEPS if "inputs.scan-type" in s.get("if", "")]


@pytest.mark.parametrize(
    "name", ["Run Trivy filesystem scanner", "Print Trivy findings table (filesystem)"]
)
@pytest.mark.parametrize(
    "scanners, skip_dirs, expected",
    [
        ("", "", "vuln"),
        ("vuln,misconfig", "platform/apps/*/upstream,vendor", "vuln,misconfig"),
    ],
)
def test_filesystem_scan_passes_scanners_and_skip_dirs(
    tmp_path, name, scanners, skip_dirs, expected
):
    scan = step(name)
    assert scan["env"]["SCANNERS"] == "${{ inputs.scanners }}"
    assert scan["env"]["SKIP_DIRS"] == "${{ inputs.skip-dirs }}"

    stub = tmp_path / "trivy"
    stub.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
    stub.chmod(0o755)
    env = {
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "SCANNERS": scanners,
        "SKIP_DIRS": skip_dirs,
        "FAIL_ON_CRITICAL": "true",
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
    ).stdout.split("\n")

    assert args[args.index("--scanners") + 1] == expected
    # An empty --skip-dirs would override a caller's trivy.yaml, so none is passed.
    if skip_dirs:
        assert args[args.index("--skip-dirs") + 1] == skip_dirs
    else:
        assert "--skip-dirs" not in args


@pytest.mark.parametrize(
    "name", ["Run Trivy image scanner", "Print Trivy findings table (image)"]
)
def test_image_scan_passes_scanners_and_skip_dirs(name):
    # Empty is passed through: trivy-action then keeps Trivy's own image default.
    assert step(name)["with"]["scanners"] == "${{ inputs.scanners }}"
    assert step(name)["with"]["skip-dirs"] == "${{ inputs.skip-dirs }}"
