"""This repo's pinned calls of its own reusables: one release, same security gate."""

import re
from pathlib import Path

import yaml

WORKFLOWS = Path(__file__).parents[2] / ".github" / "workflows"
USE = re.compile(
    r"uses:\s*ufawkes/ufawkespipe/\.github/workflows/[\w-]+\.yml@(.+)", re.IGNORECASE
)


def test_every_pinned_call_uses_the_same_release() -> None:
    pins = {
        pin.strip()
        for f in WORKFLOWS.glob("*.yml")
        for pin in USE.findall(f.read_text())
    }
    assert len(pins) == 1, pins
    assert re.fullmatch(r"[0-9a-f]{40} # v\d+\.\d+\.\d+", pins.pop())


def test_no_call_names_the_old_owner() -> None:
    # GitHub redirects git after a transfer, but not a reusable workflow call.
    old = re.compile(r"uses:\s*paruff/ufawkespipe/", re.IGNORECASE)
    stale = [f.name for f in WORKFLOWS.glob("*.yml") if old.search(f.read_text())]
    assert stale == []


def test_security_scan_still_gates_every_severity_and_secrets() -> None:
    # Since v3.0.0 severity-threshold is an exact list, and a filesystem scan runs only vuln.
    scan = yaml.safe_load((WORKFLOWS / "ci-pipeline.yml").read_text())["jobs"]
    inputs = scan["security"]["with"]
    assert set(inputs["severity-threshold"].split(",")) == {
        "UNKNOWN",
        "LOW",
        "MEDIUM",
        "HIGH",
        "CRITICAL",
    }
    assert inputs["scanners"] == "vuln,secret"


def test_python_format_check_uses_the_formatter_this_repo_uses() -> None:
    # The reusable defaults to black; this repo's hooks format with ruff.
    jobs = yaml.safe_load((WORKFLOWS / "ci-pipeline.yml").read_text())["jobs"]
    assert jobs["lint"]["with"]["formatter"] == "ruff"
