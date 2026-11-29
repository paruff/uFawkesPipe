"""Every job in a reusable workflow is traceable in its log and cannot hang (#329)."""

from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github/workflows"

# Reusable means it declares workflow_call, whatever the filename (YAML reads `on` as True).
# Jobs that call another reusable have no steps or timeout of their own.
JOBS = [
    pytest.param(job, id=f"{path.name}:{job_id}")
    for path in sorted(WORKFLOWS.glob("*.yml"))
    for workflow in [yaml.safe_load(path.read_text())]
    if "workflow_call" in workflow[True]
    for job_id, job in workflow["jobs"].items()
    if "uses" not in job
]


@pytest.mark.parametrize("job", JOBS)
def test_job_start_logs_time_sha_workflow_and_job(job):
    first = job["steps"][0]
    assert first["name"] == "job-start"
    for field in (
        "job-start:$(date",
        "sha:${{ github.sha }}",
        "workflow:${{ github.workflow }}",
        "job:${{ github.job }}",
    ):
        assert field in first["run"]


@pytest.mark.parametrize("job", JOBS)
def test_job_sets_timeout(job):
    assert "timeout-minutes" in job
