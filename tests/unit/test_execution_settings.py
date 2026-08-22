import pytest

from cms_automation.runner_app.execution_settings import ExecutionSettings


def test_execution_settings_load_valid_environment(monkeypatch):
    monkeypatch.setenv("CMS_RUNNER_MAX_CONCURRENT_JOBS", "3")
    monkeypatch.setenv("CMS_RUNNER_MAX_PENDING_JOBS", "12")
    monkeypatch.setenv("CMS_RUNNER_EXECUTION_TIMEOUT_SECONDS", "900")
    monkeypatch.setenv("CMS_RUNNER_MAX_EVIDENCE_RUNS", "250")

    settings = ExecutionSettings.from_environment()

    assert settings == ExecutionSettings(
        max_concurrent_jobs=3,
        max_pending_jobs=12,
        timeout_seconds=900,
        max_evidence_runs=250,
    )


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("CMS_RUNNER_MAX_CONCURRENT_JOBS", "0"),
        ("CMS_RUNNER_MAX_PENDING_JOBS", "1"),
        ("CMS_RUNNER_EXECUTION_TIMEOUT_SECONDS", "30"),
        ("CMS_RUNNER_EXECUTION_TIMEOUT_SECONDS", "invalid"),
        ("CMS_RUNNER_MAX_EVIDENCE_RUNS", "9"),
    ],
)
def test_execution_settings_fail_fast_for_unsafe_values(monkeypatch, name, value):
    monkeypatch.setenv(name, value)

    with pytest.raises(RuntimeError):
        ExecutionSettings.from_environment()
