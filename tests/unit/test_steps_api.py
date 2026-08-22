import pytest

from cms_automation.runner_app.api import executions, steps
from cms_automation.runner_app.execution_jobs import ExecutionJobManager
from cms_automation.runner_app.execution_models import (
    CredentialsRequest,
    ExecuteStepsRequest,
    ParseStepsRequest,
)


def test_parse_steps_uses_validated_request_model():
    result = steps.parse_steps(
        ParseStepsRequest(
            description="Hacer clic en Buscar",
            module_code="CM35",
        )
    )

    assert result["module_code"] == "CM35"
    assert result["steps"][0]["action"] == "click"


def test_execute_steps_respects_shared_execution_capacity(monkeypatch):
    manager = ExecutionJobManager(max_concurrent_jobs=1, max_pending_jobs=1)
    monkeypatch.setattr(executions, "JOB_MANAGER", manager)
    monkeypatch.setattr(steps, "browser_executable_available", lambda: True)
    request = ExecuteStepsRequest(
        steps=[{"action": "click", "selector": "#btn"}],
        module_code="CM35",
        credentials=CredentialsRequest(
            username="qa-user", password="qa-password", office="0001"
        ),
    )

    with manager.execution_slot():
        with pytest.raises(steps.HTTPException) as exc_info:
            steps.execute_steps(request)

    assert exc_info.value.status_code == 429
