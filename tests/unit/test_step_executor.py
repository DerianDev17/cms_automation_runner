import json
import subprocess
from pathlib import Path

from cms_automation.runner_app.step_executor import execute_steps_via_pytest


def test_step_executor_rejects_failed_step_even_if_script_reports_complete(monkeypatch):
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(
            args=args[0],
            returncode=0,
            stdout='trace\n{"status": "COMPLETO", "results": [{"step": 1, "status": "ok"}, {"step": 2, "status": "failed", "reason": "elemento no encontrado"}]}',
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = execute_steps_via_pytest([{"action": "click", "selector": "#btn"}], "CM14", {})

    assert result["status"] == "AUTOMATION_ERROR"


def test_step_executor_rejects_manual_validation_as_incomplete(monkeypatch):
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(
            args=args[0],
            returncode=0,
            stdout='{"status": "COMPLETO", "results": [{"step": 1, "action": "assert", "status": "ok", "reason": "validacion manual"}]}',
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = execute_steps_via_pytest([{"action": "assert"}], "CM14", {})

    assert result["status"] == "AUTOMATION_ERROR"
    assert result["results"][0]["status"] == "failed"


def test_step_executor_keeps_credentials_out_of_script_and_masks_errors(monkeypatch, tmp_path):
    captured: dict = {}
    password = 'secret-"value"'

    def fake_run(command, **kwargs):
        script_path = Path(command[1])
        captured["path"] = script_path
        captured["script"] = script_path.read_text(encoding="utf-8")
        captured["env"] = kwargs["env"]
        return subprocess.CompletedProcess(
            args=command,
            returncode=1,
            stdout=json.dumps(
                {
                    "status": "AUTOMATION_ERROR",
                    "results": [{"step": 1, "status": "error", "error": password}],
                }
            ),
            stderr=f"login failed with {password}",
        )

    monkeypatch.setattr("cms_automation.runner_app.step_executor.tempfile.gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(subprocess, "run", fake_run)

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
    assert password not in str(result)
    assert "***" in str(result)
    assert not captured["path"].exists()


def test_step_executor_uses_a_unique_temporary_script_per_execution(monkeypatch, tmp_path):
    script_paths: list[Path] = []

    def fake_run(command, **kwargs):
        script_paths.append(Path(command[1]))
        return subprocess.CompletedProcess(
            args=command,
            returncode=0,
            stdout='{"status": "COMPLETO", "results": [{"step": 1, "status": "ok"}]}',
            stderr="",
        )

    monkeypatch.setattr("cms_automation.runner_app.step_executor.tempfile.gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(subprocess, "run", fake_run)

    execute_steps_via_pytest([{"action": "click"}], "CM35", {})
    execute_steps_via_pytest([{"action": "click"}], "CM35", {})

    assert len(set(script_paths)) == 2
    assert all(not path.exists() for path in script_paths)
