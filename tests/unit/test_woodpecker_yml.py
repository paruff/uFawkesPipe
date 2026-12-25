"""Tests for .woodpecker.yml pipeline structure.

Validates step ordering, image pinning, and required commands
for the v0.2 pipeline specification.
"""

import re

import pytest


@pytest.mark.unit
class TestWoodpeckerYamlValid:
    """Basic structural validation of .woodpecker.yml."""

    def test_is_valid_yaml(self, woodpecker_config):
        """Acceptance: .woodpecker.yml parses as valid YAML."""
        assert woodpecker_config is not None

    def test_has_steps_section(self, woodpecker_config):
        """Acceptance: .woodpecker.yml has a steps list."""
        assert "steps" in woodpecker_config
        assert isinstance(woodpecker_config["steps"], list)
        assert len(woodpecker_config["steps"]) > 0

    def test_has_when_section(self, woodpecker_config):
        """Acceptance: .woodpecker.yml has a when section."""
        assert "when" in woodpecker_config


@pytest.mark.unit
class TestStepOrdering:
    """Acceptance: Pipeline steps are in the correct order per v0.2 spec."""

    def test_first_step_is_init(self, woodpecker_config):
        """Acceptance: First step (index 0) is 'init'."""
        steps = woodpecker_config["steps"]
        assert steps[0]["name"] == "init", (
            f"Step at index 0 must be 'init', got '{steps[0]['name']}'"
        )

    def test_validate_stage_before_security_stage(self, woodpecker_config):
        """Acceptance: lint steps come before security steps."""
        steps = woodpecker_config["steps"]
        names = [s["name"] for s in steps]
        pos_lint_yaml = names.index("lint-yaml")
        pos_secrets = names.index("secrets-scan")
        assert pos_lint_yaml < pos_secrets, (
            f"'lint-yaml' at index {pos_lint_yaml} must come before "
            f"'secrets-scan' at index {pos_secrets}"
        )

    def test_security_stage_after_test_stage(self, woodpecker_config):
        """Acceptance: test steps come before security steps."""
        steps = woodpecker_config["steps"]
        names = [s["name"] for s in steps]
        pos_tests = names.index("unit-tests")
        pos_secrets = names.index("secrets-scan")
        assert pos_tests < pos_secrets, (
            f"'unit-tests' at index {pos_tests} must come before "
            f"'secrets-scan' at index {pos_secrets}"
        )

    def test_generate_sbom_after_build_image(self, woodpecker_config):
        """Acceptance: generate-sbom step comes after build-image step."""
        steps = woodpecker_config["steps"]
        names = [s["name"] for s in steps]
        pos_build = names.index("build-image")
        pos_sbom = names.index("generate-sbom")
        assert pos_build < pos_sbom, (
            f"'build-image' at index {pos_build} must come before "
            f"'generate-sbom' at index {pos_sbom}"
        )

    def test_sign_image_after_generate_sbom(self, woodpecker_config):
        """Acceptance: sign-image step comes after generate-sbom step."""
        steps = woodpecker_config["steps"]
        names = [s["name"] for s in steps]
        pos_sbom = names.index("generate-sbom")
        pos_sign = names.index("sign-image")
        assert pos_sbom < pos_sign, (
            f"'generate-sbom' at index {pos_sbom} must come before "
            f"'sign-image' at index {pos_sign}"
        )


@pytest.mark.unit
class TestSecretsScanStep:
    """Acceptance: secrets-scan step is correctly configured."""

    def _get_step(self, woodpecker_config):
        """Helper: find the secrets-scan step by name."""
        steps = woodpecker_config["steps"]
        for step in steps:
            if step.get("name") == "secrets-scan":
                return step
        return None

    def test_step_exists(self, woodpecker_config):
        """Acceptance: Step named 'secrets-scan' exists in steps list."""
        step = self._get_step(woodpecker_config)
        assert step is not None, (
            "Step named 'secrets-scan' must exist in .woodpecker.yml"
        )

    def test_uses_correct_image(self, woodpecker_config):
        """Acceptance: secrets-scan uses 'zricethezav/gitleaks:v8.18.2'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'secrets-scan' not found"
        assert step["image"] == "zricethezav/gitleaks:v8.18.2", (
            f"secrets-scan must use 'zricethezav/gitleaks:v8.18.2', "
            f"got '{step.get('image')}'"
        )

    def test_has_exit_code_one_flag(self, woodpecker_config):
        """Acceptance: secrets-scan command includes '--exit-code=1'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'secrets-scan' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "--exit-code=1" in command_str, (
            f"secrets-scan must include '--exit-code=1', got: {command_str}"
        )

    def test_has_json_report_output(self, woodpecker_config):
        """Acceptance: secrets-scan writes JSON report to artifacts/security/."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'secrets-scan' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "--report-format=json" in command_str, (
            f"secrets-scan must use '--report-format=json', got: {command_str}"
        )
        assert "--report-path=artifacts/security/gitleaks.json" in command_str, (
            f"secrets-scan must write to 'artifacts/security/gitleaks.json', "
            f"got: {command_str}"
        )

    def test_has_dora_logging(self, woodpecker_config):
        """Acceptance: secrets-scan has DORA structured JSON logging."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'secrets-scan' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert ". /drone/src/scripts/dora-log.sh" in command_str, (
            "secrets-scan must source dora-log.sh (POSIX `.`) for DORA logging"
        )
        assert 'dora_start "secrets-scan"' in command_str, (
            "secrets-scan must call dora_start with step name"
        )
        assert "dora_emit" in command_str, (
            "secrets-scan must use dora_emit for structured JSON logging"
        )

    def test_image_is_pinned(self, woodpecker_config):
        """Acceptance: secrets-scan image tag is pinned (not 'latest')."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'secrets-scan' not found"
        image = step.get("image", "")
        assert "latest" not in image, (
            f"secrets-scan image must be pinned, got '{image}'"
        )
        assert ":" in image, f"secrets-scan image must have a tag, got '{image}'"


@pytest.mark.unit
class TestInitStep:
    """Acceptance: init step (WP-001) is correctly configured."""

    def test_uses_correct_image(self, woodpecker_config):
        """Acceptance: init uses 'alpine:3.20'."""
        steps = woodpecker_config["steps"]
        step = steps[0]
        assert step["image"] == "alpine:3.20", (
            f"init step must use 'alpine:3.20', got '{step.get('image')}'"
        )

    def test_creates_artifact_directories(self, woodpecker_config):
        """Acceptance: init commands create the three artifact directories."""
        steps = woodpecker_config["steps"]
        commands = steps[0].get("commands", [])
        command_str = " ".join(commands)
        for d in ["artifacts/security", "artifacts/coverage", "artifacts/tests"]:
            assert d in command_str, f"init must create '{d}', got: {command_str}"


@pytest.mark.unit
class TestValidateAgentsStep:
    """Acceptance: validate-agents step is correctly configured."""

    def _get_step(self, woodpecker_config):
        """Helper: find the validate-agents step by name."""
        steps = woodpecker_config["steps"]
        for step in steps:
            if step.get("name") == "validate-agents":
                return step
        return None

    def test_step_exists(self, woodpecker_config):
        """Acceptance: Step named 'validate-agents' exists in steps list."""
        step = self._get_step(woodpecker_config)
        assert step is not None, (
            "Step named 'validate-agents' must exist in .woodpecker.yml"
        )

    def test_uses_alpine_image(self, woodpecker_config):
        """Acceptance: validate-agents uses 'alpine:3.20'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'validate-agents' not found"
        assert step["image"] == "alpine:3.20", (
            f"validate-agents must use 'alpine:3.20', got '{step.get('image')}'"
        )

    def test_depends_on_init(self, woodpecker_config):
        """Acceptance: validate-agents depends on init step."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'validate-agents' not found"
        depends_on = step.get("depends_on", [])
        assert "init" in depends_on, (
            f"validate-agents must depend on 'init', got {depends_on}"
        )

    def test_installs_bash(self, woodpecker_config):
        """Acceptance: validate-agents installs bash via apk."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'validate-agents' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "apk add --no-cache bash" in command_str, (
            f"validate-agents must install bash, got: {command_str}"
        )

    def test_calls_validate_agents_script(self, woodpecker_config):
        """Acceptance: validate-agents calls scripts/validate-agents.sh."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'validate-agents' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "bash scripts/validate-agents.sh" in command_str, (
            f"validate-agents must call 'scripts/validate-agents.sh', got: {command_str}"
        )

    def test_has_dora_logging(self, woodpecker_config):
        """Acceptance: validate-agents has DORA structured JSON logging."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'validate-agents' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert ". /drone/src/scripts/dora-log.sh" in command_str, (
            "validate-agents must source dora-log.sh (POSIX `.`) for DORA logging"
        )
        assert 'dora_start "validate-agents"' in command_str, (
            "validate-agents must call dora_start with step name"
        )
        assert "dora_emit" in command_str, (
            "validate-agents must use dora_emit for structured JSON logging"
        )

    def test_image_is_pinned(self, woodpecker_config):
        """Acceptance: validate-agents image tag is pinned (not 'latest')."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'validate-agents' not found"
        image = step.get("image", "")
        assert "latest" not in image, (
            f"validate-agents image must be pinned, got '{image}'"
        )
        assert ":" in image, f"validate-agents image must have a tag, got '{image}'"


@pytest.mark.unit
class TestVulnScanFsStep:
    """Acceptance: vuln-scan-fs step (WP-004) is correctly configured."""

    def _get_step(self, woodpecker_config):
        """Helper: find the vuln-scan-fs step by name."""
        steps = woodpecker_config["steps"]
        for step in steps:
            if step.get("name") == "vuln-scan-fs":
                return step
        return None

    def test_step_exists(self, woodpecker_config):
        """Acceptance: Step named 'vuln-scan-fs' exists in steps list."""
        step = self._get_step(woodpecker_config)
        assert step is not None, (
            "Step named 'vuln-scan-fs' must exist in .woodpecker.yml"
        )

    def test_uses_pinned_trivy_image(self, woodpecker_config):
        """Acceptance: vuln-scan-fs uses a pinned aquasec/trivy version."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-fs' not found"
        assert step["image"] == "aquasec/trivy:0.74.0", (
            f"vuln-scan-fs must use 'aquasec/trivy:0.74.0', got '{step.get('image')}'"
        )

    def test_has_json_format_output(self, woodpecker_config):
        """Acceptance: vuln-scan-fs command includes '--format json'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-fs' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "--format json" in command_str, (
            f"vuln-scan-fs must include '--format json', got: {command_str}"
        )

    def test_output_path(self, woodpecker_config):
        """Acceptance: vuln-scan-fs writes to artifacts/security/trivy-repo.json."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-fs' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "--output artifacts/security/trivy-repo.json" in command_str, (
            f"vuln-scan-fs must write to 'artifacts/security/trivy-repo.json', "
            f"got: {command_str}"
        )

    def test_has_no_progress(self, woodpecker_config):
        """Acceptance: vuln-scan-fs command includes '--no-progress'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-fs' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "--no-progress" in command_str, (
            f"vuln-scan-fs must include '--no-progress', got: {command_str}"
        )

    def test_scans_current_dir(self, woodpecker_config):
        """Acceptance: vuln-scan-fs scans current directory ('.')."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-fs' not found"
        commands = step.get("commands", [])
        for cmd in commands:
            if "trivy fs" in cmd:
                # The '.' scan target appears before the && rc=$? pattern
                assert " --no-progress ." in cmd, (
                    f"vuln-scan-fs trivy command must include ' --no-progress .' "
                    f"as the scan target, got: {cmd}"
                )
                return
        pytest.fail("No 'trivy fs' command found in vuln-scan-fs step")

    def test_no_branch_restriction(self, woodpecker_config):
        """Acceptance: vuln-scan-fs has NO when: branch restriction."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-fs' not found"
        assert "when" not in step, (
            "vuln-scan-fs must have NO 'when' condition — "
            "it runs on every push and pull request"
        )

    def test_no_hard_gate_exit_code(self, woodpecker_config):
        """Acceptance: vuln-scan-fs does NOT use '--exit-code 1'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-fs' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "--exit-code 1" not in command_str, (
            "vuln-scan-fs must NOT include '--exit-code 1' — "
            "findings go to DefectDojo, not a pipeline gate at v0.2"
        )

    def test_has_dora_logging(self, woodpecker_config):
        """Acceptance: vuln-scan-fs has DORA structured JSON logging."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-fs' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert ". /drone/src/scripts/dora-log.sh" in command_str, (
            "vuln-scan-fs must source dora-log.sh (POSIX `.`) for DORA logging"
        )
        assert 'dora_start "vuln-scan-fs"' in command_str, (
            "vuln-scan-fs must call dora_start with step name"
        )

    def test_security_scan_removed(self, woodpecker_config):
        """Acceptance: Old 'security-scan' step is removed."""
        steps = woodpecker_config["steps"]
        names = [s.get("name") for s in steps]
        assert "security-scan" not in names, (
            "Old 'security-scan' step must be removed — "
            "replaced by 'vuln-scan-fs' and 'vuln-scan-image'"
        )


@pytest.mark.unit
class TestVulnScanImageStep:
    """Acceptance: vuln-scan-image step (WP-004) is correctly configured."""

    def _get_step(self, woodpecker_config):
        """Helper: find the vuln-scan-image step by name."""
        steps = woodpecker_config["steps"]
        for step in steps:
            if step.get("name") == "vuln-scan-image":
                return step
        return None

    def test_step_exists(self, woodpecker_config):
        """Acceptance: Step named 'vuln-scan-image' exists in steps list."""
        step = self._get_step(woodpecker_config)
        assert step is not None, (
            "Step named 'vuln-scan-image' must exist in .woodpecker.yml"
        )

    def test_uses_pinned_trivy_image(self, woodpecker_config):
        """Acceptance: vuln-scan-image uses a pinned aquasec/trivy version."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-image' not found"
        assert step["image"] == "aquasec/trivy:0.74.0", (
            f"vuln-scan-image must use 'aquasec/trivy:0.74.0', "
            f"got '{step.get('image')}'"
        )

    def test_has_json_format_output(self, woodpecker_config):
        """Acceptance: vuln-scan-image command includes '--format json'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-image' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "--format json" in command_str, (
            f"vuln-scan-image must include '--format json', got: {command_str}"
        )

    def test_output_path(self, woodpecker_config):
        """Acceptance: vuln-scan-image writes to artifacts/security/trivy-image.json."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-image' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "--output artifacts/security/trivy-image.json" in command_str, (
            f"vuln-scan-image must write to 'artifacts/security/trivy-image.json', "
            f"got: {command_str}"
        )

    def test_has_no_progress(self, woodpecker_config):
        """Acceptance: vuln-scan-image command includes '--no-progress'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-image' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "--no-progress" in command_str, (
            f"vuln-scan-image must include '--no-progress', got: {command_str}"
        )

    def test_branch_main_only(self, woodpecker_config):
        """Acceptance: vuln-scan-image has when: branch: main condition."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-image' not found"
        when = step.get("when", [])
        assert when, "vuln-scan-image must have a 'when' condition with branch: main"
        branch_found = False
        for condition in when:
            if isinstance(condition, dict) and condition.get("branch") == "main":
                branch_found = True
                break
        assert branch_found, (
            f"vuln-scan-image 'when' must include 'branch: main', got: {when}"
        )

    def test_uses_registry_username_secret(self, woodpecker_config):
        """Acceptance: vuln-scan-image has REGISTRY_USERNAME from_secret."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-image' not found"
        environment = step.get("environment", {})
        reg_user = environment.get("REGISTRY_USERNAME", {})
        assert reg_user.get("from_secret") == "registry_username", (
            f"vuln-scan-image must have REGISTRY_USERNAME from_secret, got: {reg_user}"
        )

    def test_image_ref_uses_ci_variables(self, woodpecker_config):
        """Acceptance: vuln-scan-image references CI_REPO_NAME and CI_COMMIT_SHA."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-image' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert "CI_REPO_NAME" in command_str, (
            "vuln-scan-image must reference CI_REPO_NAME for image name, "
            f"got: {command_str}"
        )
        assert "CI_COMMIT_SHA" in command_str, (
            "vuln-scan-image must reference CI_COMMIT_SHA for image tag, "
            f"got: {command_str}"
        )

    def test_has_dora_logging(self, woodpecker_config):
        """Acceptance: vuln-scan-image has DORA structured JSON logging."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'vuln-scan-image' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert ". /drone/src/scripts/dora-log.sh" in command_str, (
            "vuln-scan-image must source dora-log.sh (POSIX `.`) for DORA logging"
        )
        assert 'dora_start "vuln-scan-image"' in command_str, (
            "vuln-scan-image must call dora_start with step name"
        )


@pytest.mark.unit
class TestUploadDefectDojoStep:
    """Acceptance: upload-defectdojo step (WP-005) is correctly configured."""

    def _get_step(self, woodpecker_config):
        """Helper: find the upload-defectdojo step by name."""
        steps = woodpecker_config["steps"]
        for step in steps:
            if step.get("name") == "upload-defectdojo":
                return step
        return None

    def test_step_exists(self, woodpecker_config):
        """Acceptance: Step named 'upload-defectdojo' exists in steps list."""
        step = self._get_step(woodpecker_config)
        assert step is not None, (
            "Step named 'upload-defectdojo' must exist in .woodpecker.yml"
        )

    def test_uses_curl_image(self, woodpecker_config):
        """Acceptance: upload-defectdojo uses 'curlimages/curl:8.6.0'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        assert step["image"] == "curlimages/curl:8.6.0", (
            f"upload-defectdojo must use 'curlimages/curl:8.6.0', "
            f"got '{step.get('image')}'"
        )

    def test_has_dojo_api_token_secret(self, woodpecker_config):
        """Acceptance: upload-defectdojo has DOJO_API_TOKEN from_secret."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        environment = step.get("environment", {})
        dojo_token = environment.get("DOJO_API_TOKEN", {})
        assert dojo_token.get("from_secret") == "defectdojo_api_token", (
            f"upload-defectdojo must have DOJO_API_TOKEN from_secret: "
            f"defectdojo_api_token, got: {dojo_token}"
        )

    def test_branch_main_only(self, woodpecker_config):
        """Acceptance: upload-defectdojo has when: branch: main condition."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        when = step.get("when", [])
        assert when, "upload-defectdojo must have a 'when' condition with branch: main"
        branch_found = False
        for condition in when:
            if isinstance(condition, dict) and condition.get("branch") == "main":
                branch_found = True
                break
        assert branch_found, (
            f"upload-defectdojo 'when' must include 'branch: main', got: {when}"
        )

    def test_loops_over_gitleaks(self, woodpecker_config):
        """Acceptance: upload-defectdojo loops over gitleaks artifacts."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        command_str = " ".join(step.get("commands", []))
        assert "gitleaks" in command_str, (
            f"upload-defectdojo must reference 'gitleaks' in loop, got: {command_str}"
        )

    def test_loops_over_trivy_repo(self, woodpecker_config):
        """Acceptance: upload-defectdojo loops over trivy-repo artifacts."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        command_str = " ".join(step.get("commands", []))
        assert "trivy-repo" in command_str, (
            f"upload-defectdojo must reference 'trivy-repo' in loop, got: {command_str}"
        )

    def test_loops_over_trivy_image(self, woodpecker_config):
        """Acceptance: upload-defectdojo loops over trivy-image artifacts."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        command_str = " ".join(step.get("commands", []))
        assert "trivy-image" in command_str, (
            "upload-defectdojo must reference 'trivy-image' in loop, "
            f"got: {command_str}"
        )

    def test_checks_file_existence(self, woodpecker_config):
        """Acceptance: upload-defectdojo checks file existence before POST."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        command_str = " ".join(step.get("commands", []))
        assert '[ ! -f "$path" ]' in command_str or '[ -f "$path" ]' in command_str, (
            "upload-defectdojo must check file existence before POSTing, "
            f"got: {command_str}"
        )

    def test_scan_type_gitleaks(self, woodpecker_config):
        """Acceptance: upload-defectdojo maps gitleaks to 'Gitleaks Scan'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        command_str = " ".join(step.get("commands", []))
        assert "gitleaks" in command_str and "Gitleaks Scan" in command_str, (
            "upload-defectdojo must map 'gitleaks' to 'Gitleaks Scan', "
            f"got: {command_str}"
        )

    def test_scan_type_trivy_repo(self, woodpecker_config):
        """Acceptance: upload-defectdojo maps trivy-repo to 'Trivy Scan'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        command_str = " ".join(step.get("commands", []))
        assert "trivy-repo" in command_str and "Trivy Scan" in command_str, (
            "upload-defectdojo must map 'trivy-repo' to 'Trivy Scan', "
            f"got: {command_str}"
        )

    def test_scan_type_trivy_image(self, woodpecker_config):
        """Acceptance: upload-defectdojo maps trivy-image to 'Trivy Scan'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        command_str = " ".join(step.get("commands", []))
        assert "trivy-image" in command_str and "Trivy Scan" in command_str, (
            "upload-defectdojo must map 'trivy-image' to 'Trivy Scan', "
            f"got: {command_str}"
        )

    def test_uses_product_name(self, woodpecker_config):
        """Acceptance: upload-defectdojo uses CI_REPO_NAME for product_name."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        command_str = " ".join(step.get("commands", []))
        assert "CI_REPO_NAME" in command_str, (
            "upload-defectdojo must reference CI_REPO_NAME for product_name, "
            f"got: {command_str}"
        )

    def test_uses_engagement_name(self, woodpecker_config):
        """Acceptance: upload-defectdojo uses CI-Engagement as engagement_name."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        command_str = " ".join(step.get("commands", []))
        assert "CI-Engagement" in command_str, (
            "upload-defectdojo must use 'CI-Engagement' as engagement_name, "
            f"got: {command_str}"
        )

    def test_non_blocking(self, woodpecker_config):
        """Acceptance: upload-defectdojo does NOT exit non-zero on failure."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        # Should not contain bare 'exit' on failure paths
        # (rc capture is ok, explicit exit on failure is not)
        # Uses dora_warn for failure events (non-blocking)
        assert "dora_warn" in command_str, (
            f"upload-defectdojo must use dora_warn on failure, got: {command_str}"
        )

    def test_has_dora_logging(self, woodpecker_config):
        """Acceptance: upload-defectdojo has DORA structured JSON logging."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'upload-defectdojo' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert ". /drone/src/scripts/dora-log.sh" in command_str, (
            "upload-defectdojo must source dora-log.sh (POSIX `.`) for DORA logging"
        )
        assert 'dora_start "upload-defectdojo"' in command_str, (
            "upload-defectdojo must call dora_start with step name"
        )
        assert 'dora_end "upload-defectdojo"' in command_str, (
            "upload-defectdojo must call dora_end with step name"
        )


@pytest.mark.unit
class TestNotifyObsStep:
    """Acceptance: notify-obs step (WP-006) is correctly configured."""

    def _get_step(self, woodpecker_config):
        """Helper: find the notify-obs step by name."""
        steps = woodpecker_config["steps"]
        for step in steps:
            if step.get("name") == "notify-obs":
                return step
        return None

    def test_step_exists(self, woodpecker_config):
        """Acceptance: Step named 'notify-obs' exists in steps list."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step named 'notify-obs' must exist in .woodpecker.yml"

    def test_uses_curl_image(self, woodpecker_config):
        """Acceptance: notify-obs uses 'curlimages/curl:8.6.0'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        assert step["image"] == "curlimages/curl:8.6.0", (
            f"notify-obs must use 'curlimages/curl:8.6.0', got '{step.get('image')}'"
        )

    def test_branch_main_only(self, woodpecker_config):
        """Acceptance: notify-obs has when: branch: main condition."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        when = step.get("when", [])
        assert when, "notify-obs must have a 'when' condition with branch: main"
        branch_found = False
        for condition in when:
            if isinstance(condition, dict) and condition.get("branch") == "main":
                branch_found = True
                break
        assert branch_found, (
            f"notify-obs 'when' must include 'branch: main', got: {when}"
        )

    def test_has_otel_endpoint_secret(self, woodpecker_config):
        """Acceptance: notify-obs has OTEL_ENDPOINT from_secret."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        environment = step.get("environment", {})
        endpoint = environment.get("OTEL_ENDPOINT", {})
        assert endpoint.get("from_secret") == "otel_endpoint", (
            f"notify-obs must have OTEL_ENDPOINT from_secret: otel_endpoint, "
            f"got: {endpoint}"
        )

    def test_has_otel_headers_secret(self, woodpecker_config):
        """Acceptance: notify-obs has OTEL_HEADERS from_secret."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        environment = step.get("environment", {})
        headers = environment.get("OTEL_HEADERS", {})
        assert headers.get("from_secret") == "otel_headers", (
            f"notify-obs must have OTEL_HEADERS from_secret: otel_headers, "
            f"got: {headers}"
        )

    def test_has_dora_start_log(self, woodpecker_config):
        """Acceptance: notify-obs has DORA start log at beginning."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        assert 'dora_start "notify-obs"' in command_str, (
            "notify-obs must call dora_start with step name"
        )

    def test_has_dora_end_log(self, woodpecker_config):
        """Acceptance: notify-obs has DORA completion log at end."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        assert 'dora_end "notify-obs"' in command_str, (
            "notify-obs must call dora_end with step name"
        )

    def test_commands_post_to_otel_endpoint(self, woodpecker_config):
        """Acceptance: notify-obs commands POST to ${OTEL_ENDPOINT}/v1/traces."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        assert "/v1/traces" in command_str, (
            f"notify-obs must POST to /v1/traces, got: {command_str}"
        )

    def test_non_blocking(self, woodpecker_config):
        """Acceptance: notify-obs is non-blocking (uses || true)."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        assert "|| true" in command_str, (
            f"notify-obs must use '|| true' to be non-blocking, got: {command_str}"
        )

    def test_has_dora_logging(self, woodpecker_config):
        """Acceptance: notify-obs has DORA structured JSON logging."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert ". /drone/src/scripts/dora-log.sh" in command_str, (
            "notify-obs must source dora-log.sh (POSIX `.`) for DORA logging"
        )
        assert 'dora_start "notify-obs"' in command_str, (
            "notify-obs must call dora_start with step name"
        )
        assert 'dora_end "notify-obs"' in command_str, (
            "notify-obs must call dora_end with step name"
        )

    def test_payload_includes_service_name(self, woodpecker_config):
        """Acceptance: notify-obs payload includes service.name attribute."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        assert "service.name" in command_str, (
            "notify-obs payload must include 'service.name' attribute"
        )

    def test_payload_includes_git_commit_sha(self, woodpecker_config):
        """Acceptance: notify-obs payload includes git.commit.sha attribute."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        assert "git.commit.sha" in command_str, (
            "notify-obs payload must include 'git.commit.sha' attribute"
        )

    def test_payload_includes_pipeline_duration_ms(self, woodpecker_config):
        """Acceptance: notify-obs payload includes pipeline.duration_ms."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        assert "pipeline.duration_ms" in command_str, (
            "notify-obs payload must include 'pipeline.duration_ms' attribute"
        )

    def test_handles_missing_otel_endpoint_gracefully(self, woodpecker_config):
        """Acceptance: notify-obs handles missing OTEL_ENDPOINT gracefully."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        assert (
            "OTEL_ENDPOINT not set" in command_str
            or '[ -n "${OTEL_ENDPOINT:-}" ]' in command_str
        ), "notify-obs must handle missing OTEL_ENDPOINT gracefully"

    def test_has_dora_ingestion_url_secret(self, woodpecker_config):
        """Acceptance: notify-obs has DORA_INGESTION_URL from_secret.

        Deployments must feed DORA metrics computation via uFawkesObs's
        REST /event contract, not just the OTLP trace span above (which
        lands in Tempo but is never validated against
        deployment-event.schema.json or reaches dora/ingestion/).
        """
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        environment = step.get("environment", {})
        url = environment.get("DORA_INGESTION_URL", {})
        assert url.get("from_secret") == "dora_ingestion_url", (
            f"notify-obs must have DORA_INGESTION_URL from_secret: "
            f"dora_ingestion_url, got: {url}"
        )

    def test_has_dora_api_key_secret(self, woodpecker_config):
        """Acceptance: notify-obs has optional DORA_API_KEY from_secret."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        environment = step.get("environment", {})
        key = environment.get("DORA_API_KEY", {})
        assert key.get("from_secret") == "dora_api_key", (
            f"notify-obs must have DORA_API_KEY from_secret: dora_api_key, got: {key}"
        )

    def test_posts_deployment_event_to_dora_ingestion(self, woodpecker_config):
        """Acceptance: notify-obs POSTs to ${DORA_INGESTION_URL}/event."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        assert "${DORA_INGESTION_URL}/event" in command_str, (
            f"notify-obs must POST to \\${{DORA_INGESTION_URL}}/event, "
            f"got: {command_str}"
        )

    def test_deployment_event_payload_matches_schema_fields(self, woodpecker_config):
        """Acceptance: the DORA event payload matches deployment-event.schema.json's
        required fields (schema_version, event_type, repo, service,
        environment, commit_sha, deployed_at, status, pipeline_url)."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        for field in [
            '"schema_version"',
            '"event_type": "deployment"',
            '"repo"',
            '"service"',
            '"environment"',
            '"commit_sha"',
            '"deployed_at"',
            '"status"',
            '"pipeline_url"',
        ]:
            assert field in command_str, (
                f"DORA deployment-event payload missing required field {field}"
            )

    def test_deployment_event_uses_full_commit_sha(self, woodpecker_config):
        """Acceptance: commit_sha uses the full SHA, not the short 7-char
        one used for the OTLP span's deployment.version -- the schema
        requires ^[0-9a-f]{40}$."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        assert '"commit_sha": "${CI_COMMIT_SHA}"' in command_str, (
            f"commit_sha must use the full \\${{CI_COMMIT_SHA}}, not a "
            f"truncated form, got: {command_str}"
        )

    def test_dora_event_send_is_non_blocking(self, woodpecker_config):
        """Acceptance: the DORA event POST doesn't fail the pipeline on
        ingestion errors, matching the existing OTLP send's non-blocking
        behavior (notify-obs is a non-blocking observability step)."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'notify-obs' not found"
        command_str = " ".join(step.get("commands", []))
        dora_section = command_str[command_str.find("DORA_INGESTION_URL") :]
        assert "|| true" in dora_section or "warn" in dora_section.lower(), (
            "DORA event POST must not fail the pipeline on error"
        )


@pytest.mark.unit
class TestGenerateSbomStep:
    """Acceptance: generate-sbom step is correctly configured."""

    def _get_step(self, woodpecker_config):
        """Helper: find the generate-sbom step by name."""
        steps = woodpecker_config["steps"]
        for step in steps:
            if step.get("name") == "generate-sbom":
                return step
        return None

    def test_step_exists(self, woodpecker_config):
        """Acceptance: Step named 'generate-sbom' exists in steps list."""
        step = self._get_step(woodpecker_config)
        assert step is not None, (
            "Step named 'generate-sbom' must exist in .woodpecker.yml"
        )

    def test_uses_correct_image(self, woodpecker_config):
        """Acceptance: generate-sbom uses a pinned aquasec/trivy version."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'generate-sbom' not found"
        assert step["image"] == "aquasec/trivy:0.74.0", (
            f"generate-sbom must use 'aquasec/trivy:0.74.0', got '{step.get('image')}'"
        )

    def test_has_registry_username_secret(self, woodpecker_config):
        """Acceptance: generate-sbom has REGISTRY_USERNAME from_secret."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'generate-sbom' not found"
        environment = step.get("environment", {})
        username = environment.get("REGISTRY_USERNAME", {})
        assert username.get("from_secret") == "registry_username", (
            f"generate-sbom must have REGISTRY_USERNAME from_secret: registry_username, "
            f"got: {username}"
        )

    def test_produces_sbom_output(self, woodpecker_config):
        """Acceptance: generate-sbom produces artifacts/security/sbom.cdx.json."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'generate-sbom' not found"
        command_str = " ".join(step.get("commands", []))
        assert "sbom.cdx.json" in command_str, (
            f"generate-sbom must produce sbom.cdx.json, got: {command_str}"
        )

    def test_uses_cyclonedx_format(self, woodpecker_config):
        """Acceptance: generate-sbom uses CycloneDX format."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'generate-sbom' not found"
        command_str = " ".join(step.get("commands", []))
        assert "--format cyclonedx" in command_str, (
            f"generate-sbom must use --format cyclonedx, got: {command_str}"
        )

    def test_references_image_variable(self, woodpecker_config):
        """Acceptance: generate-sbom uses CI built-in variables for image ref."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'generate-sbom' not found"
        command_str = " ".join(step.get("commands", []))
        assert "${CI_REPO_NAME}" in command_str or "${CI_COMMIT_SHA" in command_str, (
            f"generate-sbom must use CI variables for image ref ({command_str})"
        )

    def test_has_artifacts_directory(self, woodpecker_config):
        """Acceptance: generate-sbom creates artifacts/security directory."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'generate-sbom' not found"
        command_str = " ".join(step.get("commands", []))
        assert "mkdir -p artifacts/security" in command_str, (
            f"generate-sbom must create artifacts/security directory, got: {command_str}"
        )

    def test_has_when_branch_main(self, woodpecker_config):
        """Acceptance: generate-sbom only runs on main branch."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'generate-sbom' not found"
        when = step.get("when", [])
        assert len(when) > 0, "generate-sbom must have 'when' block"
        has_main = any(w.get("branch") == "main" for w in when)
        assert has_main, f"generate-sbom must have 'when: branch: main', got: {when}"

    def test_has_dora_logging(self, woodpecker_config):
        """Acceptance: generate-sbom has DORA structured JSON logging."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'generate-sbom' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert ". /drone/src/scripts/dora-log.sh" in command_str, (
            "generate-sbom must source dora-log.sh (POSIX `.`) for DORA logging"
        )
        assert 'dora_start "generate-sbom"' in command_str, (
            "generate-sbom must call dora_start with step name"
        )


@pytest.mark.unit
class TestSignImageStep:
    """Acceptance: sign-image step is correctly configured."""

    def _get_step(self, woodpecker_config):
        """Helper: find the sign-image step by name."""
        steps = woodpecker_config["steps"]
        for step in steps:
            if step.get("name") == "sign-image":
                return step
        return None

    def test_step_exists(self, woodpecker_config):
        """Acceptance: Step named 'sign-image' exists in steps list."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step named 'sign-image' must exist in .woodpecker.yml"

    def test_uses_correct_image(self, woodpecker_config):
        """Acceptance: sign-image uses bitnami/cosign image."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'sign-image' not found"
        image = step.get("image", "")
        assert "bitnami/cosign" in image, (
            f"sign-image must use a bitnami/cosign image, got '{image}'"
        )

    def test_has_cosign_private_key_secret(self, woodpecker_config):
        """Acceptance: sign-image has COSIGN_PRIVATE_KEY from_secret."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'sign-image' not found"
        environment = step.get("environment", {})
        key = environment.get("COSIGN_PRIVATE_KEY", {})
        assert key.get("from_secret") == "cosign_private_key", (
            f"sign-image must have COSIGN_PRIVATE_KEY from_secret: cosign_private_key, "
            f"got: {key}"
        )

    def test_has_cosign_password_secret(self, woodpecker_config):
        """Acceptance: sign-image has COSIGN_PASSWORD from_secret."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'sign-image' not found"
        environment = step.get("environment", {})
        password = environment.get("COSIGN_PASSWORD", {})
        assert password.get("from_secret") == "cosign_password", (
            f"sign-image must have COSIGN_PASSWORD from_secret: cosign_password, "
            f"got: {password}"
        )

    def test_has_registry_username_secret(self, woodpecker_config):
        """Acceptance: sign-image has REGISTRY_USERNAME from_secret."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'sign-image' not found"
        environment = step.get("environment", {})
        username = environment.get("REGISTRY_USERNAME", {})
        assert username.get("from_secret") == "registry_username", (
            f"sign-image must have REGISTRY_USERNAME from_secret: registry_username, "
            f"got: {username}"
        )

    def test_uses_env_key_syntax(self, woodpecker_config):
        """Acceptance: sign-image uses '--key env://COSIGN_PRIVATE_KEY'."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'sign-image' not found"
        command_str = " ".join(step.get("commands", []))
        assert "--key env://COSIGN_PRIVATE_KEY" in command_str, (
            f"sign-image must use '--key env://COSIGN_PRIVATE_KEY', got: {command_str}"
        )

    def test_has_yes_flag(self, woodpecker_config):
        """Acceptance: sign-image includes '--yes' flag."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'sign-image' not found"
        command_str = " ".join(step.get("commands", []))
        assert "--yes" in command_str, (
            f"sign-image must include '--yes' flag, got: {command_str}"
        )

    def test_has_when_branch_main(self, woodpecker_config):
        """Acceptance: sign-image only runs on main branch."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'sign-image' not found"
        when = step.get("when", [])
        assert len(when) > 0, "sign-image must have 'when' block"
        has_main = any(w.get("branch") == "main" for w in when)
        assert has_main, f"sign-image must have 'when: branch: main', got: {when}"

    def test_has_dora_logging(self, woodpecker_config):
        """Acceptance: sign-image has DORA structured JSON logging."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'sign-image' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert ". /drone/src/scripts/dora-log.sh" in command_str, (
            "sign-image must source dora-log.sh (POSIX `.`) for DORA logging"
        )
        assert 'dora_start "sign-image"' in command_str, (
            "sign-image must call dora_start with step name"
        )


@pytest.mark.unit
class TestPolicyCheckStep:
    """Acceptance: policy-check step has timeout and is correctly configured."""

    def _get_step(self, woodpecker_config):
        """Helper: find the policy-check step by name."""
        steps = woodpecker_config["steps"]
        for step in steps:
            if step.get("name") == "policy-check":
                return step
        return None

    def test_step_exists(self, woodpecker_config):
        """Acceptance: Step named 'policy-check' exists in steps list."""
        step = self._get_step(woodpecker_config)
        assert step is not None, (
            "Step named 'policy-check' must exist in .woodpecker.yml"
        )

    def test_has_timeout(self, woodpecker_config):
        """Acceptance: policy-check has a timeout of 5 minutes."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'policy-check' not found"
        timeout = step.get("timeout")
        assert timeout == 5, f"policy-check must have timeout: 5, got: {timeout}"

    def test_uses_pinned_conftest_image(self, woodpecker_config):
        """Acceptance: policy-check uses a pinned conftest image."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'policy-check' not found"
        image = step.get("image", "")
        assert "latest" not in image, (
            f"policy-check image must be pinned, got '{image}'"
        )
        assert ":" in image, f"policy-check image must have a tag, got '{image}'"

    def test_depends_on_vuln_scan_fs(self, woodpecker_config):
        """Acceptance: policy-check depends on vuln-scan-fs."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'policy-check' not found"
        depends_on = step.get("depends_on", [])
        assert "vuln-scan-fs" in depends_on, (
            f"policy-check must depend on 'vuln-scan-fs', got: {depends_on}"
        )

    def test_has_dora_logging(self, woodpecker_config):
        """Acceptance: policy-check has DORA structured JSON logging."""
        step = self._get_step(woodpecker_config)
        assert step is not None, "Step 'policy-check' not found"
        commands = step.get("commands", [])
        command_str = " ".join(commands)
        assert ". /drone/src/scripts/dora-log.sh" in command_str, (
            "policy-check must source dora-log.sh (POSIX `.`) for DORA logging"
        )
        assert 'dora_start "policy-check"' in command_str, (
            "policy-check must call dora_start with step name"
        )


@pytest.mark.unit
class TestBuildImageIsRealCnbBuild:
    """ADR-006 / AC-PIPE-01: build-image builds and publishes with `pack`."""

    def _step(self, woodpecker_config):
        return next(s for s in woodpecker_config["steps"] if s["name"] == "build-image")

    def test_uses_a_pinned_pack_image(self, woodpecker_config):
        image = self._step(woodpecker_config)["image"]
        assert image.startswith("buildpacksio/pack:"), image
        assert not image.endswith(":latest")

    def test_pack_image_has_a_shell_for_woodpecker_commands(self, woodpecker_config):
        # The default buildpacksio/pack image is distroless (no /bin/sh), so
        # Woodpecker can't start a step with `commands:` ("exec /bin/sh: no
        # such file"). Only the `-base` (ubuntu) variant has a shell.
        assert self._step(woodpecker_config)["image"].endswith("-base")

    def test_runs_pack_build_and_publishes_the_tag_later_steps_scan(
        self, woodpecker_config
    ):
        commands = " ".join(self._step(woodpecker_config)["commands"])
        assert "pack build" in commands
        assert "--publish" in commands
        # POSIX sh has no ${var:0:7}; the short SHA comes from cut.
        assert (
            '"$REGISTRY_USERNAME/${CI_REPO_NAME}:'
            '$(echo "$CI_COMMIT_SHA" | cut -c1-7)"' in commands
        )

    def test_pack_image_has_ca_certificates(self, woodpecker_config):
        # buildpacks/pack#2488: -base had no CA bundle until 0.40.11, so pack
        # failed with "x509: certificate signed by unknown authority".
        image = self._step(woodpecker_config)["image"]
        match = re.fullmatch(r"buildpacksio/pack:(\d+)\.(\d+)\.(\d+)-base", image)
        assert match, image
        assert tuple(int(p) for p in match.groups()) >= (0, 40, 11), image

    def test_registry_username_is_not_a_braced_variable(self, woodpecker_config):
        # Woodpecker pre-processes ${...} in the YAML and secrets aren't in
        # scope, so ${REGISTRY_USERNAME} became empty on the NAS.
        for name in ("vuln-scan-image", "build-image", "generate-sbom", "sign-image"):
            step = next(s for s in woodpecker_config["steps"] if s["name"] == name)
            assert "${REGISTRY_USERNAME" not in " ".join(step["commands"]), name

    def test_mounts_the_docker_socket_pack_needs(self, woodpecker_config):
        # pack runs the builder in a container, so it needs a Docker daemon
        # even with --publish.
        step = self._step(woodpecker_config)
        assert "/var/run/docker.sock:/var/run/docker.sock" in step["volumes"]

    def test_is_not_a_placeholder(self, woodpecker_config):
        commands = " ".join(self._step(woodpecker_config)["commands"]).lower()
        assert "placeholder" not in commands

    def test_registry_credentials_come_from_secrets(self, woodpecker_config):
        env = self._step(woodpecker_config)["environment"]
        assert env["REGISTRY_USERNAME"]["from_secret"] == "registry_username"
        assert env["REGISTRY_PASSWORD"]["from_secret"] == "registry_password"


class TestNotifyObsLeadTimeAndFailure:
    """#220: notify-obs reports failed runs and sends lead-time fields."""

    def _commands(self, woodpecker_config):
        step = next(s for s in woodpecker_config["steps"] if s["name"] == "notify-obs")
        return step, " ".join(step["commands"])

    def test_runs_on_failure_as_well(self, woodpecker_config):
        # Woodpecker 3 rejects the old `runs_on` key; status lives in `when`.
        step, _ = self._commands(woodpecker_config)
        assert "runs_on" not in step
        statuses = {
            status for cond in step["when"] for status in cond.get("status", [])
        }
        assert statuses >= {"success", "failure"}

    def test_status_is_not_hardcoded_success(self, woodpecker_config):
        _, commands = self._commands(woodpecker_config)
        dora = commands[commands.find("schema_version") :]
        assert '"status": "success"' not in dora
        # Without braces: Woodpecker fills in ${...} before the run, when this isn't set.
        assert "$CI_PIPELINE_STATUS" in commands
        assert "${CI_PIPELINE_STATUS" not in commands
        assert "failed" in commands

    def test_payload_carries_lead_time_fields(self, woodpecker_config):
        _, commands = self._commands(woodpecker_config)
        assert "first_commit_at" in commands
        assert "pr_merged_at" in commands
