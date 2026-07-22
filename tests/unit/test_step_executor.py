import subprocess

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
