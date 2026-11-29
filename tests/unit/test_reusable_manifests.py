"""Behaviour of reusable-manifests.yml: rendering, schema and policy checks (#325)."""

import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOW = (
    Path(__file__).parents[2] / ".github" / "workflows" / "reusable-manifests.yml"
)

# Each stub logs its call. kustomize and helm print a manifest unless the target is
# named "empty", and fail when it is named "broken" or does not exist.
STUB = """#!/bin/sh
echo "$(basename "$0") $*" >> "$LOG"
case "$*" in *broken*) exit 1 ;; esac
case "$(basename "$0") $1" in
  "kustomize build") dir=$2 ;;
  "helm template") dir=$3 ;;
  *) exit 0 ;;
esac
[ -d "$dir" ] || exit 1
case "$dir" in *empty*) ;; *) echo "kind: ConfigMap" ;; esac
"""


def job():
    return yaml.safe_load(WORKFLOW.read_text())["jobs"]["manifests"]


def step(name):
    return next(s for s in job()["steps"] if s.get("name") == name)


def run(name, cwd, files=(), dirs=(), **env):
    for path in files:
        file = cwd / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("kind: ConfigMap\n")
    for path in dirs:
        (cwd / path).mkdir(parents=True, exist_ok=True)
    bin_dir = cwd / "bin"
    bin_dir.mkdir(exist_ok=True)
    for tool in ("kustomize", "helm", "kubeconform", "conftest"):
        (bin_dir / tool).write_text(STUB)
        (bin_dir / tool).chmod(0o755)
    log = cwd / "log"
    log.write_text("")
    base = {
        "KUSTOMIZE_DIRS": "",
        "CHART_DIRS": "",
        "MANIFEST_PATHS": "",
        "KUBERNETES_VERSION": "master",
        "IGNORE_MISSING_SCHEMAS": "false",
        "RENDERED": str(cwd / "rendered"),
    }
    result = subprocess.run(
        ["bash", "-eo", "pipefail", "-c", step(name)["run"]],
        cwd=cwd,
        env={
            **base,
            **env,
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "LOG": str(log),
        },
        capture_output=True,
        text=True,
    )
    return result, log.read_text().splitlines()


def rendered(cwd):
    return sorted(p.name for p in (cwd / "rendered").iterdir())


def test_renders_each_kustomize_directory_a_glob_matches(tmp_path):
    result, calls = run(
        "Render manifests",
        tmp_path,
        dirs=["k/a", "k/b"],
        KUSTOMIZE_DIRS="k/*\n",
    )
    assert result.returncode == 0, result.stderr
    assert calls == ["kustomize build k/a", "kustomize build k/b"]
    assert len(rendered(tmp_path)) == 2


def test_lints_and_templates_each_chart(tmp_path):
    result, calls = run(
        "Render manifests",
        tmp_path,
        dirs=["c/a"],
        CHART_DIRS="c/a",
        KUBERNETES_VERSION="1.34.0",
    )
    assert result.returncode == 0, result.stderr
    assert "helm lint c/a" in calls
    assert (
        "helm template release-name c/a --include-crds --kube-version 1.34.0" in calls
    )
    assert len(rendered(tmp_path)) == 1


def test_copies_every_manifest_under_a_path(tmp_path):
    result, _ = run(
        "Render manifests",
        tmp_path,
        files=["m/a.yaml", "m/sub/a.yaml", "m/b.yml", "m/c.json", "m/README.md"],
        MANIFEST_PATHS="m",
    )
    assert result.returncode == 0, result.stderr
    assert len(rendered(tmp_path)) == 4


@pytest.mark.parametrize(
    "env",
    [
        {},  # nothing to check must not pass
        {"KUSTOMIZE_DIRS": "missing"},
        {"KUSTOMIZE_DIRS": "k/*"},  # a glob that matches nothing
        {"KUSTOMIZE_DIRS": "empty"},
        {"KUSTOMIZE_DIRS": "broken"},
        {"CHART_DIRS": "broken"},
        {"CHART_DIRS": "empty"},
        {"MANIFEST_PATHS": "missing"},
        {"MANIFEST_PATHS": "docs"},  # a directory with no manifest in it
    ],
)
def test_render_fails(tmp_path, env):
    result, _ = run(
        "Render manifests",
        tmp_path,
        files=["docs/README.md"],
        dirs=["empty", "broken"],
        **env,
    )
    assert result.returncode != 0


@pytest.mark.parametrize("ignore", ["true", "false"])
def test_schema_check_is_strict_over_the_rendered_manifests(tmp_path, ignore):
    result, calls = run(
        "Validate schemas (kubeconform)", tmp_path, IGNORE_MISSING_SCHEMAS=ignore
    )
    assert result.returncode == 0, result.stderr
    (call,) = calls
    assert "-strict" in call
    assert call.endswith(str(tmp_path / "rendered"))
    assert ("-ignore-missing-schemas" in call) == (ignore == "true")


def test_policy_check_tests_the_rendered_manifests(tmp_path):
    result, calls = run(
        "Check policies (Conftest)",
        tmp_path,
        files=["policy/k8s/deny.rego"],
        POLICY_DIRECTORY="policy",
    )
    assert result.returncode == 0, result.stderr
    assert calls == [
        f"conftest test --policy policy --all-namespaces {tmp_path / 'rendered'}"
    ]


@pytest.mark.parametrize("files", [[], ["policy/README.md"], ["policy/deny_test.rego"]])
def test_policy_directory_without_policies_fails(tmp_path, files):
    result, calls = run(
        "Check policies (Conftest)",
        tmp_path,
        files=files,
        POLICY_DIRECTORY="policy",
    )
    assert result.returncode != 0
    assert "No policies" in result.stdout
    assert calls == []


def test_job_shape():
    manifests = job()
    assert manifests["timeout-minutes"] == "${{ inputs.timeout-minutes }}"
    assert manifests["permissions"] == {"contents": "read"}
    steps = manifests["steps"]
    assert steps[0]["name"] == "job-start"
    assert steps[-1]["name"] == "job-finish"
    assert steps[-1]["if"] == "always()"
    assert step("Checkout code")["with"]["persist-credentials"] is False
    assert step("Check policies (Conftest)")["if"] == "inputs.policy-directory != ''"
    # Every downloaded tool is checked against its publisher's checksum.
    assert len(re.findall(r'^fetch "', step("Install tools")["run"], re.MULTILINE)) == 4
    assert "sha256sum -c" in step("Install tools")["run"]
