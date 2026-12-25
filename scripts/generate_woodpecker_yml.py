#!/usr/bin/env python3
"""Generate .woodpecker.yml from an app repo's .fawkespipe.yml contract.

See docs/ai-sdlc/v2.0.0/consolidate-sec-design.md (PIPE-009) for the field -> step mapping this implements.

Usage:
    generate_woodpecker_yml.py [--contract PATH] [--output PATH] [--check]

--check regenerates in memory and compares against --output without writing;
exits 1 if they differ (or --output is missing) so it can gate CI on drift
between .fawkespipe.yml and the committed .woodpecker.yml.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

STAGE_ORDER = (
    "lint",
    "test",
    "sast",
    "dependency_scan",
    "build",
    "image_scan",
    "dast",
    "defectdojo",
    "push",
    "deploy",
    "notify_obs",
)

# These only read the source, so they start together (test still waits for lint).
CHECK_STAGES = ("lint", "test", "sast", "dependency_scan")

# Shared workspace path where scan steps drop machine-readable reports for
# the defectdojo stage to pick up. Steps run in separate containers but
# share the Woodpecker workspace volume, so files written here by one step
# are visible to later steps in the same pipeline run.
ARTIFACTS_DIR = "artifacts/security"

_LANGUAGE_IMAGES = {
    "java": "maven:3.9-eclipse-temurin-21",
    "python": "python:3.12-slim",
    "nodejs": "node:20-slim",
    "go": "golang:1.22",
}


class ContractError(Exception):
    """Raised when .fawkespipe.yml is missing, malformed, or unsupported."""


def load_contract(path: Path) -> dict:
    if not path.is_file():
        raise ContractError(
            f"{path} not found — every app repo built by uFawkesPipe must have a .fawkespipe.yml at its root"
        )
    try:
        with path.open() as f:
            contract = yaml.safe_load(f)
    except yaml.YAMLError as exc:
        raise ContractError(f"{path} is not valid YAML: {exc}") from exc
    if not isinstance(contract, dict):
        raise ContractError(f"{path} must contain a YAML mapping at the top level")
    app = contract.get("app")
    if not isinstance(app, dict) or "language" not in app:
        raise ContractError(f"{path} is missing required field 'app.language'")
    return contract


def _stage_enabled(contract: dict, stage_name: str) -> bool:
    stage = contract.get("stages", {}).get(stage_name, {})
    return bool(stage.get("enabled", False))


def _language_image(language: str) -> str:
    if language not in _LANGUAGE_IMAGES:
        raise ContractError(
            f"unsupported app.language '{language}' — supported: {', '.join(sorted(_LANGUAGE_IMAGES))}"
        )
    return _LANGUAGE_IMAGES[language]


def _language_command(stage: dict, language: str, stage_name: str) -> str:
    for entry in stage.get("commands", []):
        if entry.get("language") == language:
            return entry["cmd"]
    raise ContractError(
        f"stages.{stage_name}.commands has no entry for app.language '{language}'"
    )


def _otel_trace_prefix(step_name: str) -> str:
    """P3-4: source the OTEL trace wrapper, start the span, and set a trap so
    otel_span_end fires with the real exit status even if a later command in
    this step fails under Woodpecker's default `set -e` (verified: a plain
    trailing call would never run once an earlier command aborts the step).
    Only used in steps whose image has curl (sonar-scanner-cli, zap-stable,
    curlimages/curl) — see scripts/otel-trace.sh for why the others don't."""
    return (
        # $CI_WORKSPACE, not /drone/src (Woodpecker 3 differs). App repos don't
        # carry the helper, so fall back to no-op functions when it's absent.
        'T="$CI_WORKSPACE/scripts/otel-trace.sh"; '
        'if [ -f "$T" ]; then . "$T"; else otel_span_start() { :; }; otel_span_end() { :; }; fi; '
        f'otel_span_start "{step_name}" && '
        f'trap \'otel_span_end "{step_name}" "$([ "$?" = 0 ] && echo ok || echo error)"\' EXIT'
    )


def _lint_step(contract: dict) -> dict:
    language = contract["app"]["language"]
    return {
        "name": "lint",
        "image": _language_image(language),
        "commands": [_language_command(contract["stages"]["lint"], language, "lint")],
    }


def _test_step(contract: dict) -> dict:
    language = contract["app"]["language"]
    step = {
        "name": "test",
        "image": _language_image(language),
        "commands": [_language_command(contract["stages"]["test"], language, "test")],
    }
    if _stage_enabled(contract, "lint"):
        step["depends_on"] = ["lint"]
    return step


def _sast_step(contract: dict) -> list[dict]:
    """Sonar, Trivy and Bandit each get their own step: no single image has all three."""
    sast_cfg = contract.get("stages", {}).get("sast", {})
    sonarqube_cfg = sast_cfg.get("sonarqube", {})
    quality_gate = sonarqube_cfg.get("qualityGate", True)
    commands = [
        _otel_trace_prefix("sast"),
        'sonar-scanner -Dsonar.projectKey="$SONARQUBE_PROJECT_KEY"',
    ]

    if quality_gate:
        # Polls /api/qualitygates/project_status (.projectStatus.status), at most
        # 60 x 5s (NONE = analysis not processed yet, keep waiting), so a stuck analysis fails the step instead of hanging it.
        commands.append(
            'STATUS="PENDING"; TRIES=0; '
            'while { [ "$STATUS" = "PENDING" ] || [ "$STATUS" = "NONE" ]; } && [ "$TRIES" -lt 60 ]; do '
            "  sleep 5; TRIES=$((TRIES+1)); "
            '  STATUS=$(curl -s -u "$SONARQUBE_TOKEN:" '
            '    "$SONARQUBE_URL/api/qualitygates/project_status?projectKey=$SONARQUBE_PROJECT_KEY" '
            "    | python3 -c \"import sys,json; print(json.load(sys.stdin).get('projectStatus',{}).get('status','PENDING'))\" "
            "    || echo PENDING); "
            '  echo "Quality gate status: $STATUS"; '
            "done; "
            'if [ "$STATUS" != "OK" ]; then '
            '  echo "Quality gate failed or timed out with status: $STATUS"; '
            "  exit 1; "
            "fi"
        )

    project_key = sonarqube_cfg.get("projectKey") or contract["app"]["name"]
    sonar = {
        "name": "sast",
        "image": "sonarsource/sonar-scanner-cli:latest",
        "environment": {
            # SONAR_* are read natively by sonar-scanner; SONARQUBE_* by the gate poll.
            "SONAR_HOST_URL": {"from_secret": "sonarqube_url"},
            "SONAR_TOKEN": {"from_secret": "sonarqube_token"},
            "SONARQUBE_URL": {"from_secret": "sonarqube_url"},
            "SONARQUBE_TOKEN": {"from_secret": "sonarqube_token"},
            "SONARQUBE_PROJECT_KEY": project_key,
        },
        "commands": commands,
    }
    return [sonar, *_sast_trivy_steps(sast_cfg), *_sast_bandit_steps(sast_cfg)]


def _sast_trivy_steps(sast_cfg: dict) -> list[dict]:
    cfg = sast_cfg.get("trivy", {})
    if not cfg.get("enabled", True):
        return []
    severity = cfg.get("severity", "HIGH,CRITICAL")
    return [
        {
            "name": "sast-trivy",
            "image": "aquasec/trivy:0.74.0",
            "commands": [f"trivy fs --severity {severity} --exit-code 1 ."],
        }
    ]


def _sast_bandit_steps(sast_cfg: dict) -> list[dict]:
    cfg = sast_cfg.get("bandit", {})
    if not cfg.get("enabled", True):
        return []
    severity = cfg.get("severity", "MEDIUM").lower()
    confidence = cfg.get("confidence", "MEDIUM").lower()
    return [
        {
            "name": "sast-bandit",
            "image": "python:3.12-slim",
            "commands": [
                "pip install --no-cache-dir bandit",
                f"mkdir -p {ARTIFACTS_DIR}",
                # Report for the DefectDojo upload; the gate below decides pass/fail.
                f"bandit -r src/ -ll -ii -f json -o {ARTIFACTS_DIR}/bandit.json || true",
                # -s/-c are --skips/--config; thresholds are --severity-level/--confidence-level.
                # Bandit exits non-zero itself when issues meet the threshold.
                f"bandit -r src/ --severity-level {severity} --confidence-level {confidence}",
            ],
        }
    ]


def _dependency_scan_step(contract: dict) -> dict:
    dep_cfg = contract.get("stages", {}).get("dependency_scan", {})
    tools = dep_cfg.get("tools", ["trivy"])

    if tools == ["osv-scanner"]:
        licenses = dep_cfg.get("licenses", [])
        # --licenses reports on licenses against an allowlist; osv-scanner
        # itself exits non-zero on either a vulnerability or a license
        # outside the allowlist, so no separate --exit-code flag exists.
        license_flag = f" --licenses={','.join(licenses)}" if licenses else ""
        return {
            "name": "dependency-scan",
            "image": "ghcr.io/google/osv-scanner:latest",
            "commands": [
                f"mkdir -p {ARTIFACTS_DIR}",
                (
                    "osv-scanner scan source --recursive --format=json "
                    f"--output-file={ARTIFACTS_DIR}/osv.json --all-packages"
                    f"{license_flag} -- ."
                ),
            ],
        }

    if tools == ["trivy"]:
        return {
            "name": "dependency-scan",
            "image": "aquasec/trivy:latest",
            "commands": [
                f"mkdir -p {ARTIFACTS_DIR}",
                (
                    "trivy fs --exit-code 1 --format json "
                    f"--output {ARTIFACTS_DIR}/trivy-repo.json ."
                ),
            ],
        }

    raise ContractError(
        f"unsupported dependency_scan.tools {tools} — supported: [trivy], [osv-scanner]"
    )


def _image_ref(contract: dict) -> str:
    """The image reference build/image-scan/push must all agree on. Uses
    the contract's build.image.namespace/name when given — previously
    every one of these steps hardcoded $CI_REPO_NAME instead, silently
    ignoring that config, and $CI_REPO_NAME isn't always populated
    (confirmed: empty under `woodpecker-cli exec --local` even with
    --repo set, breaking `docker build -t $CI_REPO_NAME` outright)."""
    image_cfg = contract.get("build", {}).get("image", {})
    namespace = image_cfg.get("namespace")
    name = image_cfg.get("name")
    if namespace and name:
        return f"{namespace}/{name}"
    return "$CI_REPO_NAME"


# Same pinned image as this repo's own build-image step (ADR-006).
_PACK_IMAGE = "buildpacksio/pack:0.40.11-base"  # -base has a shell (default is distroless); 0.40.11 is the first with CA certs (pack#2488)


def _registry_env() -> dict:
    return {
        "REGISTRY_USERNAME": {"from_secret": "registry_username"},
        "REGISTRY_PASSWORD": {"from_secret": "registry_password"},
    }


def _cnb_ref(contract: dict) -> str:
    """Tagged reference `pack build --publish` pushes to."""
    ref = _image_ref(contract)
    if ref == "$CI_REPO_NAME":
        # No braces on REGISTRY_USERNAME: Woodpecker pre-processes ${...} in the
        # YAML and secrets aren't in its scope, so it would become empty.
        ref = "$REGISTRY_USERNAME/${CI_REPO_NAME}"
    return f"{ref}:${{CI_COMMIT_SHA:0:7}}"


def _build_step(contract: dict) -> dict:
    build_cfg = contract.get("build", {})
    builder = build_cfg.get("builder", "cnb")
    image_ref = _image_ref(contract)
    if builder == "cnb":
        cnb_builder = build_cfg.get("cnb", {}).get(
            "builder", "paketobuildpacks/builder:base"
        )
        return {
            "name": "build",
            "image": _PACK_IMAGE,
            "environment": _registry_env(),
            "commands": [
                'mkdir -p "$HOME/.docker"',
                "AUTH=$(printf '%s:%s' \"$REGISTRY_USERNAME\" \"$REGISTRY_PASSWORD\" | base64 | tr -d '\\n')",
                # shortcut: Docker Hub only; other registries need their own auths key.
                'printf \'{"auths":{"https://index.docker.io/v1/":{"auth":"%s"}}}\' "$AUTH" > "$HOME/.docker/config.json"',
                f"pack build {_cnb_ref(contract)} --builder {cnb_builder} --path . --publish",
            ],
            # pack runs the builder in a container, so it needs a Docker daemon even
            # with --publish. Mounting the socket needs the Woodpecker repo to be
            # trusted (Settings > Trusted > Volumes) and is root-equivalent on the agent.
            "volumes": ["/var/run/docker.sock:/var/run/docker.sock"],
            # Publishing needs the registry secrets, which pull_request runs don't get.
            "when": {"event": ["push", "manual"], "branch": "main"},
        }
    elif builder == "docker":
        docker_cfg = build_cfg.get("docker", {})
        dockerfile = docker_cfg.get("dockerfile", "Dockerfile")
        context = docker_cfg.get("context", ".")
        cmd = f"docker build -f {dockerfile} -t {image_ref} {context}"
    else:
        raise ContractError(
            f"unsupported build.builder '{builder}' — supported: cnb, docker"
        )
    return {"name": "build", "image": "docker:24-cli", "commands": [cmd]}


def _image_scan_step(contract: dict) -> dict:
    is_cnb = contract.get("build", {}).get("builder", "cnb") == "cnb"
    ref = _cnb_ref(contract) if is_cnb else _image_ref(contract)
    step: dict[str, object] = {
        "name": "image-scan",
        "image": "aquasec/trivy:latest",
        "commands": [
            f"mkdir -p {ARTIFACTS_DIR}",
            (
                "trivy image --exit-code 1 --format json "
                f"--output {ARTIFACTS_DIR}/trivy-image.json {ref}"
            ),
        ],
    }
    if is_cnb:  # the image is in the registry, so the scan needs the same login
        step["environment"] = _registry_env()
        # Only these runs build and publish an image to scan.
        step["when"] = {"event": ["push", "manual"], "branch": "main"}
    return step


def _dast_step(contract: dict) -> list[dict]:
    dast_cfg = contract.get("stages", {}).get("dast", {})
    target_url = dast_cfg.get("target_url", "")
    tool = dast_cfg.get("tool", "zap")
    fail_on = dast_cfg.get("fail_on", "HIGH")
    timeout = dast_cfg.get("timeout", 300)
    # Optional: with none, only the baseline scan runs.
    openapi_url = dast_cfg.get("openapi_url")
    # dast.rules ("Default Policy" in examples) has no wired ZAP config-file
    # equivalent yet — it would need a generated -c rules file, not just a name.
    # Not implemented; see docs/KNOWN_LIMITATIONS.md.

    if not target_url:
        raise ContractError("dast.target_url is required when dast.enabled is true")

    if tool != "zap":
        raise ContractError(f"unsupported dast.tool '{tool}' — supported: zap")

    # ZAP's own exit code is already non-zero on any WARN or FAIL alert.
    # fail_on: HIGH (default) means only FAIL-level alerts should break the
    # build, so pass -I to have ZAP ignore WARN-level ones.
    ignore_warn_flag = " -I" if fail_on == "HIGH" else ""
    # ZAP's -T is minutes; the contract's timeout is seconds.
    timeout_mins = max(1, round(timeout / 60))

    # ZAP runs as the non-root `zap` user and insists on /zap/wrk. The
    # workspace is root-owned, so a root prep step makes the reports dir
    # writable, and /zap/wrk (zap-owned) is symlinked to it: relative -r/-x
    # paths then land in artifacts/security where defectdojo-upload reads them.
    prep = {
        "name": "dast-prep",
        "image": "busybox:1.36.1",
        "commands": [f"mkdir -p {ARTIFACTS_DIR}", f"chmod 777 {ARTIFACTS_DIR}"],
    }
    commands = [
        _otel_trace_prefix("dast"),
        f'ln -sfn "$CI_WORKSPACE/{ARTIFACTS_DIR}" /zap/wrk',
        (
            f"zap-baseline.py -t {target_url} -T {timeout_mins} "
            f"-r zap-baseline.html -x zap-baseline.xml{ignore_warn_flag}"
        ),
    ]
    if openapi_url:
        commands.append(
            f"zap-api-scan.py -t {openapi_url} -f openapi -T {timeout_mins} "
            f"-r zap-api.html -x zap-api.xml{ignore_warn_flag}"
        )

    return [
        prep,
        {
            "name": "dast",
            "image": "zaproxy/zap-stable:latest",
            "commands": commands,
        },
    ]


def _defectdojo_step(contract: dict) -> dict:
    dd_cfg = contract.get("stages", {}).get("defectdojo", {})
    url = dd_cfg.get("url", "http://defectdojo-nginx:8080")
    engagement = dd_cfg.get("engagement_name", "CI-Engagement")

    # (report path, DefectDojo parser name). A report that a given pipeline
    # never produced (e.g. bandit disabled) is silently skipped at runtime —
    # same non-blocking pattern as this repo's own .woodpecker.yml.
    # NOTE: "OSV Scan" is DefectDojo's documented parser name as of this
    # writing but hasn't been confirmed against a live DefectDojo instance
    # in this repo (none is running here) — verify before first real use.
    reports = [
        (f"{ARTIFACTS_DIR}/trivy-repo.json", "Trivy Scan"),
        (f"{ARTIFACTS_DIR}/trivy-image.json", "Trivy Scan"),
        (f"{ARTIFACTS_DIR}/bandit.json", "Bandit Scan"),
        (f"{ARTIFACTS_DIR}/zap-baseline.xml", "ZAP Scan"),
        (f"{ARTIFACTS_DIR}/zap-api.xml", "ZAP Scan"),
        (f"{ARTIFACTS_DIR}/osv.json", "OSV Scan"),
    ]
    # Woodpecker joins `commands` into one script, so the function and FAILED
    # persist across entries. auto_create_context creates the product and
    # engagement on first import; any non-201 fails the step (after all
    # reports were tried). No ${...}: Woodpecker would pre-process it.
    upload_fn = (
        'FAILED=0; upload() { [ -f "$1" ] || return 0; '
        'CODE=$(curl -s -o /dev/null -w "%{http_code}" '
        f'-X POST "{url}/api/v2/import-scan/" '
        '-H "Authorization: Token $DEFECTDOJO_API_TOKEN" '
        '-F "active=true" -F "verified=false" '
        '-F "scan_type=$2" '
        f'-F "engagement_name={engagement}" '
        '-F "product_name=$CI_REPO_NAME" '
        '-F "product_type_name=Research and Development" '
        '-F "auto_create_context=true" '
        '-F "file=@$1") || CODE=000; '
        'echo "$1 -> HTTP $CODE"; [ "$CODE" = "201" ] || FAILED=1; }'
    )
    commands = (
        [_otel_trace_prefix("defectdojo-upload"), upload_fn]
        + [f'upload "{path}" "{scan_type}"' for path, scan_type in reports]
        + ['[ "$FAILED" = "0" ]']
    )

    return {
        "name": "defectdojo-upload",
        "image": "curlimages/curl:8.6.0",
        # Woodpecker does not auto-inject secrets into a step's environment —
        # each one must be declared explicitly, same as this repo's own
        # upload-defectdojo step in .woodpecker.yml.
        "environment": {
            "DEFECTDOJO_API_TOKEN": {"from_secret": "defectdojo_api_token"}
        },
        "commands": commands,
        # status: also upload the reports of a pipeline whose scan step failed;
        # manual: runs started from the API/UI, not only webhooks.
        "when": {
            "event": ["push", "manual"],
            "branch": "main",
            "status": ["success", "failure"],
        },
    }


def _push_step(contract: dict) -> dict | None:
    if contract.get("build", {}).get("builder", "cnb") == "cnb":
        return None  # `pack build --publish` already pushed the image
    return {
        "name": "push",
        "image": "docker:24-cli",
        "commands": [f"docker push {_image_ref(contract)}"],
    }


def _deploy_step(contract: dict) -> dict:
    deploy_cfg = contract.get("stages", {}).get("deploy", {})
    target = deploy_cfg.get("target", "docker")

    if target == "docker":
        port = deploy_cfg.get("port", 8000)
        network = deploy_cfg.get("network", "ufawkespipe_default")
        env_file = deploy_cfg.get("env_file", "")
        env_file_flag = f" --env-file {env_file}" if env_file else ""
        commands = [
            (
                f"docker run -d --name $CI_REPO_NAME "
                f"--network {network} "
                f"-p {port}:8000 "
                f"--restart unless-stopped "
                f"{env_file_flag} "
                f"${{REGISTRY_USERNAME}}/${{CI_REPO_NAME}}:${{CI_COMMIT_SHA:0:7}}"
            ),
        ]
    elif target == "compose":
        compose_file = deploy_cfg.get("compose_file", "docker-compose.yml")
        service_name = deploy_cfg.get("service_name", "$CI_REPO_NAME")
        commands = [
            f"docker compose -f {compose_file} up -d {service_name}",
        ]
    elif target == "ssh":
        host = deploy_cfg.get("host", "")
        user = deploy_cfg.get("user", "root")
        port = deploy_cfg.get("port", 22)
        ssh_key = deploy_cfg.get("ssh_key", "")
        if not host:
            raise ContractError("deploy.host is required when deploy.target is ssh")
        if not ssh_key:
            raise ContractError("deploy.ssh_key is required when deploy.target is ssh")
        # REGISTRY_USERNAME/CI_REPO_NAME/CI_COMMIT_SHA only exist in the deploy
        # container's own environment, not on the remote host — so the
        # remote command must be double-quoted, letting the LOCAL shell
        # expand them before ssh ever sends the string. Doubled braces
        # (${{VAR}}) make the f-string emit a literal ${VAR} for that local
        # shell to expand (single braces here previously raised NameError:
        # name 'REGISTRY_USERNAME' is not defined on every call).
        commands = [
            (
                f"ssh -i {ssh_key} -p {port} {user}@{host} "
                f'"docker pull ${{REGISTRY_USERNAME}}/${{CI_REPO_NAME}}:${{CI_COMMIT_SHA:0:7}} && '
                f"docker stop ${{CI_REPO_NAME}} 2>/dev/null || true && "
                f"docker rm ${{CI_REPO_NAME}} 2>/dev/null || true && "
                f"docker run -d --name ${{CI_REPO_NAME}} -p 8000:8000 --restart unless-stopped "
                f'${{REGISTRY_USERNAME}}/${{CI_REPO_NAME}}:${{CI_COMMIT_SHA:0:7}}"'
            ),
        ]
    else:
        raise ContractError(
            f"unsupported deploy.target '{target}' — supported: docker, compose, ssh"
        )

    return {
        "name": "deploy",
        "image": "docker:24-cli",
        "commands": commands,
        # manual too, like notify-obs: a step can't wait for one its event filters out.
        "when": {
            "event": ["push", "manual"],
            "branch": "main",
        },
    }


# Fields required by contracts/dora-events/deployment-event.schema.json.
_DORA_BODY_CMD = (
    r"""BODY=$(printf '{"schema_version":"1.0","event_type":"deployment","repo":"%s","""
    r""""service":"%s","environment":"production","commit_sha":"%s","deployed_at":"%s","""
    r""""status":"%s","pipeline_url":"%s"}' "$CI_REPO" "$CI_REPO_NAME" "$CI_COMMIT_SHA" """
    r""""$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$DEPLOY_STATUS" "$CI_PIPELINE_URL")"""
)


def _notify_obs_step(contract: dict) -> dict:
    """Send the deployment event uFawkesObs counts for DORA (same payload as this
    repo's own notify-obs step). shortcut: no first_commit_at/pr_merged_at lookup,
    so lead time is not computed; add it when an app repo needs it."""
    environment = {"DORA_INGESTION_URL": {"from_secret": "dora_ingestion_url"}}
    # Woodpecker errors with `secret "..." not found` for any referenced secret
    # that doesn't exist, so the bearer key is referenced only when opted in.
    if contract["stages"]["notify_obs"].get("api_key", False):
        environment["DORA_API_KEY"] = {"from_secret": "dora_api_key"}
    return {
        "name": "notify-obs",
        "image": "curlimages/curl:8.6.0",
        "environment": environment,
        "commands": [
            '[ -n "$DORA_INGESTION_URL" ] || { echo "dora_ingestion_url secret is not set"; exit 1; }',
            # No braces: Woodpecker fills in ${...} before the run, when this isn't set yet.
            'DEPLOY_STATUS=success; [ "$CI_PIPELINE_STATUS" = "success" ] || DEPLOY_STATUS=failed',
            _DORA_BODY_CMD,
            # Arguments built with `set --` so no ${...} reaches Woodpecker's pre-processor.
            'set -- -s -o /dev/null -w "%{http_code}" -X POST "$DORA_INGESTION_URL/event" -H "Content-Type: application/json"',
            '[ -z "$DORA_API_KEY" ] || set -- "$@" -H "Authorization: Bearer $DORA_API_KEY"',
            'CODE=$(curl "$@" -d "$BODY")',
            'echo "DORA event HTTP $CODE"',
            '[ "$CODE" = "201" ]',
        ],
        "failure": "ignore",
        # `runs_on` is rejected by Woodpecker 3; a status filter in `when` is the
        # v3 way to also run after a failed pipeline. `manual` lets the run be
        # started by hand where GitHub can't deliver webhooks.
        "when": {
            "event": ["push", "manual"],
            "branch": "main",
            "status": ["success", "failure"],
        },
    }


_STEP_BUILDERS = {
    "lint": _lint_step,
    "test": _test_step,
    "sast": _sast_step,
    "dependency_scan": _dependency_scan_step,
    "build": _build_step,
    "image_scan": _image_scan_step,
    "dast": _dast_step,
    "defectdojo": _defectdojo_step,
    "push": _push_step,
    "deploy": _deploy_step,
    "notify_obs": _notify_obs_step,
}


def _runs_whenever(earlier: dict, step: dict) -> bool:
    """Whether `earlier` is kept on every run that keeps `step`."""
    wide, narrow = earlier.get("when", {}), step.get("when", {})
    if "event" in wide and not set(narrow.get("event", ["any"])) <= set(wide["event"]):
        return False
    return "branch" not in wide or wide["branch"] == narrow.get("branch")


def _wait_for_earlier_steps(steps: list[dict], checks: set[str]) -> None:
    """Make every step after the checks wait for all the steps before it.

    Woodpecker runs steps in file order until one has `depends_on`; then every step
    without one starts at once. `test` has one when lint is on, so without this the
    image was pushed, and a successful deployment reported, before the tests ran.
    A step can't wait for one that its event filters out: Woodpecker rejects the file.
    """
    if not any("depends_on" in step for step in steps):
        return
    reached: dict[str, set[str]] = {}  # step -> all it waits for, directly or not
    for i, step in enumerate(steps):
        if step["name"] not in checks:
            earlier = [s["name"] for s in steps[:i] if _runs_whenever(s, step)]
            implied = set().union(*(reached[name] for name in earlier))
            step["depends_on"] = [name for name in earlier if name not in implied]
        waits = step.get("depends_on", [])
        reached[step["name"]] = set(waits).union(*(reached[name] for name in waits))


def render(contract: dict) -> str:
    """Render full .woodpecker.yml text from a parsed .fawkespipe.yml contract."""
    steps: list = []
    checks: set[str] = set()
    for name in STAGE_ORDER:
        if not _stage_enabled(contract, name):
            continue
        built = _STEP_BUILDERS[name](contract)
        if built is None:
            continue
        built = built if isinstance(built, list) else [built]
        steps.extend(built)
        if name in CHECK_STAGES:
            checks.update(step["name"] for step in built)
    if not steps:
        raise ContractError(
            "no stages are enabled in .fawkespipe.yml — nothing to build"
        )
    _wait_for_earlier_steps(steps, checks)

    header = [
        "# Generated by scripts/generate_woodpecker_yml.py from .fawkespipe.yml",
        "# Do not edit by hand — edit .fawkespipe.yml and run `make generate-pipeline`.",
        "# CI should run `generate_woodpecker_yml.py --check` to gate on drift.",
    ]
    timeout = contract.get("advanced", {}).get("timeout")
    if timeout is not None:
        header.append(
            f"# advanced.timeout: {timeout} minutes — Woodpecker CE has no native per-pipeline "
            "YAML timeout field; configure via repo settings (see docs/KNOWN_LIMITATIONS.md L-005)."
        )

    body = yaml.safe_dump({"steps": steps}, sort_keys=False)
    return "\n".join(header) + "\n\n" + body


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", default=".fawkespipe.yml", type=Path)
    parser.add_argument("--output", default=".woodpecker.yml", type=Path)
    parser.add_argument(
        "--check", action="store_true", help="Check for drift without writing --output"
    )
    args = parser.parse_args(argv)

    try:
        contract = load_contract(args.contract)
        rendered = render(contract)
    except ContractError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.check:
        current = args.output.read_text() if args.output.is_file() else None
        if current != rendered:
            print(
                f"error: {args.output} is stale relative to {args.contract} — "
                "run `make generate-pipeline` and commit the result",
                file=sys.stderr,
            )
            return 1
        return 0

    args.output.write_text(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
