"""Behaviour of the image reusables: build, SBOM, sign and the Python golden path (#326)."""

import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(__file__).parents[2] / ".github" / "workflows"
DIGEST = "sha256:" + "a" * 64
IMAGE = f"ghcr.io/org/app@{DIGEST}"

# Each stub logs its call. docker answers a digest lookup; git reports a staged
# change; gh reports $OPEN_PR as the open pull request.
STUB = """#!/bin/sh
tool=$(basename "$0")
echo "$tool $*" >> "$LOG"
case "$tool $*" in
  "docker login"*) cat >> "$LOG.stdin" ;;
  "docker buildx imagetools inspect"*) echo "$RESOLVED" ;;
  "git diff --staged --quiet") exit 1 ;;
  "git merge-base"*) exit "${NEWER:-1}" ;;
  "gh pr list"*) echo "$OPEN_PR" ;;
  "syft "*) echo "{}" > sbom.json ;;
esac
"""


def load(name):
    return yaml.safe_load((WORKFLOWS / f"reusable-{name}.yml").read_text())


def inputs(name):
    config = load(name)
    return config.get("on", config.get(True))["workflow_call"]["inputs"]


def step(workflow, job, name):
    return next(
        s for s in load(workflow)["jobs"][job]["steps"] if s.get("name") == name
    )


def run(workflow, job, name, cwd, **env):
    bin_dir = cwd / "bin"
    bin_dir.mkdir(exist_ok=True)
    for tool in ("docker", "cosign", "syft", "git", "gh", "pytest", "sleep"):
        (bin_dir / tool).write_text(STUB)
        (bin_dir / tool).chmod(0o755)
    for file in ("log", "log.stdin", "output", "summary"):
        (cwd / file).write_text("")
    result = subprocess.run(
        ["bash", "-eo", "pipefail", "-c", step(workflow, job, name)["run"]],
        cwd=cwd,
        env={
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "LOG": str(cwd / "log"),
            "GITHUB_OUTPUT": str(cwd / "output"),
            "GITHUB_STEP_SUMMARY": str(cwd / "summary"),
            "RESOLVED": DIGEST,
            "OPEN_PR": "",
            **env,
        },
        capture_output=True,
        text=True,
    )
    return result, (cwd / "log").read_text().splitlines()


def outputs(cwd):
    return dict(
        line.split("=", 1) for line in (cwd / "output").read_text().splitlines()
    )


LOGIN = [("image-build", "build"), ("sbom", "sbom"), ("image-sign", "sign")]


@pytest.mark.parametrize("workflow,job", LOGIN)
@pytest.mark.parametrize(
    "registry,password,sent",
    [
        ("ghcr.io", "", "token"),
        ("ghcr.io", "secret", "secret"),
        ("registry.test", "secret", "secret"),
        # The GitHub token must never reach another registry.
        ("registry.test", "", ""),
    ],
)
def test_registry_login(tmp_path, workflow, job, registry, password, sent):
    result, calls = run(
        workflow,
        job,
        "Log in to registry",
        tmp_path,
        REGISTRY=registry,
        IMAGE_REF=f"{registry}/org/app:1",
        REGISTRY_USERNAME="bot",
        REGISTRY_PASSWORD=password,
        TOKEN="token",
    )
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "log.stdin").read_text().strip() == sent
    assert calls == (
        [f"docker login {registry} -u bot --password-stdin"] if sent else []
    )


def test_build_reports_a_lowercase_digest_reference(tmp_path):
    result, _ = run(
        "image-build",
        "build",
        "Image reference",
        tmp_path,
        REGISTRY="ghcr.io",
        IMAGE_NAME="Org/App",
        DIGEST=DIGEST,
    )
    assert result.returncode == 0, result.stderr
    assert outputs(tmp_path) == {"image": "ghcr.io/org/app", "image-ref": IMAGE}


def test_build_tags_the_commit_and_never_latest_by_default():
    assert inputs("image-build")["tags"]["default"] == "type=sha,prefix="
    assert "latest=false" in str(load("image-build"))


@pytest.mark.parametrize(
    "ref,source",
    [(IMAGE, f"registry:{IMAGE}"), ("", "dir:src")],
)
def test_sbom_scans_the_image_or_the_directory(tmp_path, ref, source):
    result, calls = run(
        "sbom",
        "sbom",
        "Generate SBOM",
        tmp_path,
        IMAGE_REF=ref,
        SCAN_PATH="src",
        FORMAT="cyclonedx-json",
    )
    assert result.returncode == 0, result.stderr
    assert calls == [f"syft scan {source} -o cyclonedx-json=sbom.json"]


@pytest.mark.parametrize(
    "ref",
    [
        "ghcr.io/org/app:abc1234",
        "ghcr.io/org/app",
        IMAGE,
        f"ghcr.io/org/app:abc1234@{DIGEST}",
        "localhost:5000/org/app:1",
    ],
)
def test_signing_resolves_any_reference_to_a_digest(tmp_path, ref):
    result, _ = run("image-sign", "sign", "Resolve digest", tmp_path, IMAGE_REF=ref)
    assert result.returncode == 0, result.stderr
    repo = "localhost:5000/org/app" if "5000" in ref else "ghcr.io/org/app"
    assert outputs(tmp_path)["image-ref"] == f"{repo}@{DIGEST}"


def test_signing_stops_when_the_digest_cannot_be_resolved(tmp_path):
    result, _ = run(
        "image-sign",
        "sign",
        "Resolve digest",
        tmp_path,
        IMAGE_REF="ghcr.io/org/app:1",
        RESOLVED="",
    )
    assert result.returncode != 0


def test_sign_and_attest_use_the_digest(tmp_path):
    result, calls = run("image-sign", "sign", "Sign", tmp_path, DIGEST_REF=IMAGE)
    assert result.returncode == 0, result.stderr
    assert calls == [f"cosign sign --yes {IMAGE}"]

    (tmp_path / "sbom.json").write_text('{"bomFormat": "CycloneDX"}')
    result, calls = run(
        "image-sign",
        "sign",
        "Attest SBOM",
        tmp_path,
        DIGEST_REF=IMAGE,
        SBOM_TYPE="cyclonedx",
    )
    assert result.returncode == 0, result.stderr
    assert calls == [
        f"cosign attest --yes --predicate sbom.json --type cyclonedx {IMAGE}"
    ]


@pytest.mark.parametrize(
    "sbom_type,fmt", [("cyclonedx", "cyclonedx-json"), ("spdxjson", "spdx-json")]
)
def test_signing_generates_the_sbom_it_was_not_given(tmp_path, sbom_type, fmt):
    result, calls = run(
        "image-sign",
        "sign",
        "Generate SBOM",
        tmp_path,
        DIGEST_REF=IMAGE,
        SBOM_TYPE=sbom_type,
    )
    assert result.returncode == 0, result.stderr
    assert calls == [f"syft scan registry:{IMAGE} -o {fmt}=sbom.json"]


@pytest.mark.parametrize("attest", ["true", "false"])
def test_verify_checks_the_signer_and_the_calling_repository(tmp_path, attest):
    result, calls = run(
        "image-sign",
        "sign",
        "Verify",
        tmp_path,
        DIGEST_REF=IMAGE,
        SBOM_TYPE="cyclonedx",
        ATTEST=attest,
        IDENTITY="^https://signer/",
        ISSUER="https://issuer",
        SOURCE_REPOSITORY="org/app",
    )
    assert result.returncode == 0, result.stderr
    flags = (
        "--certificate-identity-regexp ^https://signer/ "
        "--certificate-oidc-issuer https://issuer "
        "--certificate-github-workflow-repository org/app"
    )
    expected = [f"cosign verify {flags} {IMAGE}"]
    if attest == "true":
        expected.append(f"cosign verify-attestation --type cyclonedx {flags} {IMAGE}")
    assert calls == expected


@pytest.mark.parametrize("name", ["image-sign", "python-service-golden-path"])
def test_default_identity_is_this_reusable_and_can_be_replaced(name):
    identity = inputs(name)["certificate-identity-regexp"]["default"]
    signer = (
        "https://github.com/uFawkes/uFawkesPipe/"
        ".github/workflows/reusable-image-sign.yml@refs/tags/v2.1.0"
    )
    assert re.search(identity, signer)
    assert re.search(
        identity, signer.replace("uFawkes/uFawkesPipe", "ufawkes/ufawkespipe")
    )
    assert not re.search(identity, signer.replace("uFawkes/", "someone/"))
    assert not re.search(identity, signer.replace("image-sign", "other"))
    env = step("image-sign", "sign", "Verify")["env"]
    assert env["IDENTITY"] == "${{ inputs.certificate-identity-regexp }}"
    assert env["SOURCE_REPOSITORY"] == (
        "${{ inputs.source-repository || github.repository }}"
    )


@pytest.mark.parametrize(
    "floor,extra", [("", ""), ("80", " --cov-fail-under=80")], ids=["none", "floor"]
)
def test_coverage_floor_is_optional(tmp_path, floor, extra):
    result, calls = run(
        "python-service-golden-path",
        "test",
        "Test",
        tmp_path,
        COVERAGE_FAIL_UNDER=floor,
        COVERAGE_SOURCE="app",
        TEST_PATH="tests",
    )
    assert result.returncode == 0, result.stderr
    assert calls == [f"pytest --cov=app --cov-report=term-missing{extra} tests"]


def test_golden_path_composes_the_reusables_in_order():
    jobs = load("python-service-golden-path")["jobs"]
    for job, workflow in [
        ("build", "image-build"),
        ("scan", "security-scanning"),
        ("sbom", "sbom"),
        ("sign", "image-sign"),
    ]:
        assert jobs[job]["uses"] == f"./.github/workflows/reusable-{workflow}.yml"
    assert jobs["build"]["needs"] == "test"
    assert set(jobs["sign"]["needs"]) == {"build", "scan", "sbom"}
    assert set(jobs["gitops"]["needs"]) == {"build", "sign"}
    # Everything after build consumes the digest that was built, not a tag.
    digest = "${{ needs.build.outputs.image-ref }}"
    for job in ("scan", "sbom", "sign"):
        assert jobs[job]["with"]["image-ref"] == digest
    assert jobs["scan"]["with"]["fail-on-critical"] is True
    # Nothing is published from a pull request or a side branch.
    assert "github.event_name == 'push'" in jobs["build"]["if"]
    assert "default_branch" in jobs["build"]["if"]


MANIFEST = """\
metadata:
  labels:
    app.kubernetes.io/version: old
spec:
  containers:
    - image: ghcr.io/org/app:old
    - image: ghcr.io/org/app-sidecar:old
"""


def bump(cwd, manifest, name="Org/App", **env):
    (cwd / "deployment.yaml").write_text(manifest)
    return run(
        "python-service-golden-path",
        "gitops",
        "Bump image tag",
        cwd,
        IMAGE_NAME=name,
        MANIFEST_FILE="deployment.yaml",
        NEW_TAG="1234567",
        GITHUB_SHA="1234567abc",
        **env,
    )


def test_bumps_only_this_image_and_quotes_the_version_label(tmp_path):
    result, _ = bump(tmp_path, MANIFEST)
    assert result.returncode == 0, result.stderr
    text = (tmp_path / "deployment.yaml").read_text()
    assert "image: ghcr.io/org/app:1234567\n" in text
    assert "image: ghcr.io/org/app-sidecar:old\n" in text
    # An all-digit short SHA must stay a string, or Kubernetes rejects the label.
    assert yaml.safe_load(text)["metadata"]["labels"] == {
        "app.kubernetes.io/version": "1234567"
    }


def test_bump_fails_when_the_manifest_does_not_use_the_image(tmp_path):
    result, _ = bump(tmp_path, MANIFEST, name="org/other")
    assert result.returncode != 0
    assert "::error::" in result.stdout


@pytest.mark.parametrize("auto_merge", ["true", "false"])
@pytest.mark.parametrize("open_pr", ["", "7"])
def test_gitops_pull_request(tmp_path, auto_merge, open_pr):
    result, calls = run(
        "python-service-golden-path",
        "gitops",
        "Open GitOps pull request",
        tmp_path,
        IMAGE_NAME="org/app",
        MANIFEST_FILE="deployment.yaml",
        NEW_TAG="1234567",
        BASE="main",
        AUTO_MERGE=auto_merge,
        GITHUB_SHA="1234567abc",
        OPEN_PR=open_pr,
    )
    assert result.returncode == 0, result.stderr
    assert "git push --force origin gitops/app-1234567" in calls
    assert any(c.startswith("gh pr create") for c in calls) == (not open_pr)
    assert any(c.startswith("gh pr merge") for c in calls) == (auto_merge == "true")
    assert inputs("python-service-golden-path")["auto-merge"]["default"] is False


@pytest.mark.parametrize(
    "workflow", ["image-build", "sbom", "image-sign", "python-service-golden-path"]
)
def test_job_shape(workflow):
    config = load(workflow)
    assert config["permissions"] == {}
    for job in config["jobs"].values():
        assert "permissions" in job
        if "uses" in job:
            continue
        assert "timeout-minutes" in job
        assert job["steps"][0]["name"] == "job-start"
        assert job["steps"][-1]["name"] == "job-finish"
        for s in job["steps"]:
            # Inputs reach the shell through env, never by interpolation.
            assert "${{ inputs." not in s.get("run", "")
            if "uses" in s:
                assert re.search(r"@[0-9a-f]{40}$", s["uses"]), s["uses"]


def test_an_older_run_does_not_roll_the_manifest_back(tmp_path):
    result, calls = bump(tmp_path, MANIFEST, NEWER="0")
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "deployment.yaml").read_text() == MANIFEST
    assert "git merge-base --is-ancestor 1234567abc old" in calls
    assert load("python-service-golden-path")["jobs"]["gitops"]["concurrency"]


@pytest.mark.parametrize(
    "sbom_type,body",
    [("cyclonedx", '{"spdxVersion": "2.3"}'), ("spdxjson", '{"bomFormat": "x"}')],
)
def test_attest_rejects_an_sbom_of_another_format(tmp_path, sbom_type, body):
    (tmp_path / "sbom.json").write_text(body)
    result, calls = run(
        "image-sign",
        "sign",
        "Attest SBOM",
        tmp_path,
        DIGEST_REF=IMAGE,
        SBOM_TYPE=sbom_type,
    )
    assert result.returncode != 0
    assert calls == []


def test_golden_path_forwards_the_signing_inputs():
    passed = load("python-service-golden-path")["jobs"]["sign"]["with"]
    for name in (
        "certificate-identity-regexp",
        "certificate-oidc-issuer",
        "cosign-version",
    ):
        assert passed[name] == f"${{{{ inputs.{name} }}}}"
        golden = inputs("python-service-golden-path")[name]["default"]
        assert golden == inputs("image-sign")[name]["default"]


def test_no_artifact_name_without_an_upload():
    assert step("sbom", "sbom", "Artifact name")["if"] == "inputs.upload-artifact"


def test_qemu_image_is_pinned():
    qemu = next(
        s
        for s in load("image-build")["jobs"]["build"]["steps"]
        if "setup-qemu" in s.get("uses", "")
    )
    assert re.search(r"binfmt:qemu-v[\d.]+$", qemu["with"]["image"])


def test_image_scan_honours_the_severity_threshold():
    # trivy-action drops the severity filter for SARIF unless told otherwise.
    scan = step("security-scanning", "security-scan", "Run Trivy image scanner")
    assert scan["with"]["limit-severities-for-sarif"] is True
