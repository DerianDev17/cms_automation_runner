import json
import subprocess
from pathlib import Path

import pytest
from pydantic import ValidationError

from cms_automation.runner_app import step_executor
from cms_automation.runner_app.execution_models import (
    CredentialsRequest,
    ExecuteStepsRequest,
)
from cms_automation.runner_app.process_control import process_group_options
from cms_automation.runner_app.step_executor import (
    _generate_playwright_script,
    _normalize_step_execution_result,
    execute_steps_via_pytest,
)


class FakeProcess:
    def __init__(self, *, returncode: int | None, stdout: str, stderr: str = "") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.was_terminated = False

    def communicate(self, timeout: int | None = None) -> tuple[str, str]:
        return self.stdout, self.stderr

    def poll(self) -> int | None:
        return self.returncode

    def terminate(self) -> None:
        self.was_terminated = True
        self.returncode = -15


@pytest.fixture(autouse=True)
def isolated_step_evidence_root(monkeypatch, tmp_path):
    monkeypatch.setattr(step_executor, "EVIDENCE_ROOT", tmp_path / "evidencias")


def test_step_executor_rejects_failed_step_even_if_script_reports_complete(monkeypatch):
    def fake_popen(*args, **kwargs):
        return FakeProcess(
            returncode=0,
            stdout='trace\n{"status": "COMPLETO", "results": [{"step": 1, "status": "ok"}, {"step": 2, "status": "failed", "reason": "elemento no encontrado"}]}',
        )

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    result = execute_steps_via_pytest([{"action": "click", "selector": "#btn"}], "CM14", {})

    assert result["status"] == "AUTOMATION_ERROR"


def test_step_executor_rejects_manual_validation_as_incomplete(monkeypatch):
    def fake_popen(*args, **kwargs):
        return FakeProcess(
            returncode=0,
            stdout='{"status": "COMPLETO", "results": [{"step": 1, "action": "assert", "status": "ok", "reason": "validacion manual"}]}',
        )

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    result = execute_steps_via_pytest([{"action": "assert"}], "CM14", {})

    assert result["status"] == "AUTOMATION_ERROR"
    assert result["results"][0]["status"] == "failed"


def test_step_executor_rejects_assertion_without_a_verified_selector():
    result = _normalize_step_execution_result(
        {
            "status": "COMPLETO",
            "results": [{"step": 1, "action": "assert", "status": "ok"}],
        },
        [{"action": "assert", "selector": None}],
    )

    assert result["status"] == "AUTOMATION_ERROR"
    assert result["results"][0]["status"] == "failed"
    assert result["results"][0]["reason"] == "selector u objetivo de validacion requerido"


def test_step_executor_accepts_semantic_target_as_verified_assertion():
    result = _normalize_step_execution_result(
        {
            "status": "COMPLETO",
            "results": [{"step": 1, "action": "assert", "status": "ok"}],
        },
        [{"action": "assert", "target": "Resultado final"}],
    )

    assert result["status"] == "COMPLETO"
    assert result["results"][0]["status"] == "ok"


def test_step_executor_accepts_completed_capture_without_selector():
    result = _normalize_step_execution_result(
        {
            "status": "COMPLETO",
            "results": [{"step": 1, "action": "capture", "status": "ok"}],
        },
        [{"action": "capture"}],
    )

    assert result["status"] == "COMPLETO"


def test_step_executor_never_approves_a_manual_step():
    result = _normalize_step_execution_result(
        {
            "status": "COMPLETO",
            "results": [{"step": 1, "action": "manual", "status": "ok"}],
        },
        [{"action": "manual"}],
    )

    assert result["status"] == "AUTOMATION_ERROR"
    assert result["results"][0]["status"] == "failed"
    assert "manual" in result["results"][0]["reason"]


def test_step_executor_keeps_credentials_out_of_script_and_masks_errors(monkeypatch, tmp_path):
    captured: dict = {}
    password = 'secret-"value"'

    def fake_popen(command, **kwargs):
        script_path = Path(command[1])
        captured["path"] = script_path
        captured["script"] = script_path.read_text(encoding="utf-8")
        captured["env"] = kwargs["env"]
        captured.update(kwargs)
        return FakeProcess(
            returncode=1,
            stdout=json.dumps(
                {
                    "status": "AUTOMATION_ERROR",
                    "results": [{"step": 1, "status": "error", "error": password}],
                }
            ),
            stderr=f"login failed for qa-user with {password}",
        )

    monkeypatch.setattr("cms_automation.runner_app.step_executor.tempfile.gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    result = execute_steps_via_pytest(
        [{"action": "click", "selector": "#btn"}],
        'CM35\"; raise RuntimeError()',
        {"username": "qa-user", "password": password, "office": "001"},
    )

    assert password not in captured["script"]
    assert "qa-user" not in captured["script"]
    compile(captured["script"], str(captured["path"]), "exec")
    assert captured["env"]["ADMIN_PASS"] == password
    assert captured["env"]["ADMIN_USER"] == "qa-user"
    assert all(captured[key] == value for key, value in process_group_options().items())
    assert password not in str(result)
    assert "qa-user" not in str(result)
    assert "***" in str(result)
    assert not captured["path"].exists()


def test_step_executor_uses_a_unique_temporary_script_per_execution(monkeypatch, tmp_path):
    script_paths: list[Path] = []

    def fake_popen(command, **kwargs):
        script_paths.append(Path(command[1]))
        return FakeProcess(
            returncode=0,
            stdout='{"status": "COMPLETO", "results": [{"step": 1, "status": "ok"}]}',
        )

    monkeypatch.setattr("cms_automation.runner_app.step_executor.tempfile.gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    execute_steps_via_pytest([{"action": "click"}], "CM35", {})
    execute_steps_via_pytest([{"action": "click"}], "CM35", {})

    assert len(set(script_paths)) == 2
    assert all(not path.exists() for path in script_paths)


def test_step_executor_isolates_and_registers_evidence_per_run(monkeypatch):
    evidence_directories: list[Path] = []

    def fake_popen(*args, **kwargs):
        evidence_directory = Path(kwargs["env"]["CMS_RUNNER_EVIDENCE_DIR"])
        evidence_directory.mkdir(parents=True)
        evidence_directories.append(evidence_directory)
        return FakeProcess(
            returncode=0,
            stdout='{"status": "COMPLETO", "results": [{"step": 1, "action": "click", "status": "ok"}]}',
        )

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    first = execute_steps_via_pytest(
        [{"action": "click", "selector": "#btn"}], "CM35", {}
    )
    second = execute_steps_via_pytest(
        [{"action": "click", "selector": "#btn"}], "CM35", {}
    )

    assert evidence_directories[0] != evidence_directories[1]
    assert all(path.name == "CM35" for path in evidence_directories)
    assert first["run_id"] == evidence_directories[0].parent.name
    assert second["run_id"] == evidence_directories[1].parent.name
    for result, evidence_directory in zip(
        (first, second), evidence_directories, strict=True
    ):
        summary = json.loads(
            (evidence_directory.parent / "summary.json").read_text(encoding="utf-8")
        )
        assert result["evidence_path"] == str(evidence_directory)
        assert summary["results"][0]["run_id"] == result["run_id"]
        assert summary["results"][0]["module_code"] == "CM35"


def test_step_executor_terminates_process_after_timeout(monkeypatch, tmp_path):
    class TimeoutProcess(FakeProcess):
        def communicate(self, timeout: int | None = None) -> tuple[str, str]:
            if timeout is not None:
                raise subprocess.TimeoutExpired("steps", timeout)
            return "", ""

    process = TimeoutProcess(returncode=None, stdout="")
    monkeypatch.setattr("cms_automation.runner_app.step_executor.tempfile.gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(subprocess, "Popen", lambda *args, **kwargs: process)

    result = execute_steps_via_pytest([{"action": "click"}], "CM35", {})

    assert result["status"] == "TIMEOUT"
    assert result["results"] == []
    assert result["run_id"]
    assert Path(result["evidence_path"]).parent.name == result["run_id"]
    assert process.was_terminated is True


def test_step_request_rejects_unsafe_wait_and_base_url():
    with pytest.raises(ValidationError):
        ExecuteStepsRequest(
            steps=[{"action": "wait", "value": "999999"}],
            module_code="CM35",
            credentials=CredentialsRequest(
                username="qa-user", password="qa-password", office="0001"
            ),
        )

    with pytest.raises(ValidationError):
        CredentialsRequest(base_url="file:///sensitive/path")


@pytest.mark.parametrize(
    ("step", "expected_error"),
    [
        ({"action": "click"}, "selector obligatorio"),
        ({"action": "assert", "selector": "   "}, "selector obligatorio"),
        (
            {"action": "fill", "selector": "#tarjeta"},
            "valor obligatorio",
        ),
        (
            {"action": "select", "selector": "#estado", "value": "   "},
            "valor obligatorio",
        ),
        (
            {"action": "click", "target": "Tarjeta 4232160000000001"},
            "datos de prueba",
        ),
    ],
)
def test_step_request_rejects_incomplete_browser_actions(step, expected_error):
    with pytest.raises(ValidationError, match=expected_error):
        ExecuteStepsRequest(
            steps=[step],
            module_code="CM35",
            credentials=CredentialsRequest(
                username="qa-user", password="qa-password", office="0001"
            ),
        )


def test_step_request_accepts_semantic_target_without_css_selector():
    request = ExecuteStepsRequest(
        steps=[{"action": "click", "target": "Solicitar"}],
        module_code="CM02",
        credentials=CredentialsRequest(
            username="qa-user", password="qa-password", office="0001"
        ),
    )

    assert request.steps[0].selector is None
    assert request.steps[0].target == "Solicitar"


def test_generated_script_resolves_semantic_locators_and_compiles():
    script = _generate_playwright_script(
        [{"action": "click", "target": "Solicitar"}],
        "CM02",
    )

    compile(script, "generated_steps.py", "exec")
    assert "resolve_step_locator" in script
    assert 'target = step.get("target")' in script
    assert 'elif action == "capture"' in script
    assert 'elif action == "manual"' in script
    assert "force=True" not in script
    assert "page.wait_for_timeout(5000)" not in script


def test_execution_requests_require_explicit_credentials():
    with pytest.raises(ValidationError, match="Credenciales obligatorias"):
        ExecuteStepsRequest(
            steps=[{"action": "click", "selector": "#btn"}],
            module_code="CM35",
            credentials=CredentialsRequest(),
        )
