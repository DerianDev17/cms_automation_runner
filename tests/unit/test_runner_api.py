import subprocess

import pytest
from fastapi import HTTPException

from runner_app import __main__ as runner_main
from runner_app.api import evidence, executions
from runner_app.app import APP_VERSION, create_app
from runner_app.execution_history import ExecutionHistoryItem, ExecutionHistoryStore


def test_create_app_exposes_health_route():
    application = create_app()

    assert "/health" in application.openapi()["paths"]
    assert application.version == APP_VERSION


def test_runner_cli_uses_canonical_import_path(monkeypatch):
    captured: dict[str, object] = {}

    def fake_run(app_path: str, **kwargs: object) -> None:
        captured["app_path"] = app_path
        captured.update(kwargs)

    monkeypatch.setattr(runner_main.uvicorn, "run", fake_run)

    runner_main.main(["--host", "127.0.0.1", "--port", "8000", "--reload"])

    assert captured == {
        "app_path": "runner_app.app:app",
        "host": "127.0.0.1",
        "port": 8000,
        "reload": True,
    }


def test_evidence_path_rejects_parent_traversal(monkeypatch, tmp_path):
    evidence_root = tmp_path / "evidencias"
    evidence_root.mkdir()
    (tmp_path / "secret.txt").write_text("secreto", encoding="utf-8")
    monkeypatch.setattr(evidence, "EVIDENCE_ROOT", evidence_root)

    with pytest.raises(HTTPException) as exc_info:
        evidence.serve_evidence_file("../secret.txt")

    assert exc_info.value.status_code == 404


def test_evidence_list_returns_url_safe_relative_paths(monkeypatch, tmp_path):
    evidence_root = tmp_path / "evidencias"
    run_dir = evidence_root / "run-1" / "CM83"
    run_dir.mkdir(parents=True)
    (run_dir / "captura.png").write_bytes(b"png")
    monkeypatch.setattr(evidence, "EVIDENCE_ROOT", evidence_root)

    result = evidence.list_evidence("run-1")

    assert result["files"][0]["relative_path"] == "run-1/CM83/captura.png"


def test_execution_uses_server_catalog_instead_of_client_path(monkeypatch, tmp_path):
    captured: dict[str, object] = {}

    def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        captured["command"] = command
        return subprocess.CompletedProcess(
            args=command,
            returncode=0,
            stdout="1 passed in 0.01s",
            stderr="",
        )

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(executions.subprocess, "run", fake_run)
    request = executions.RunModuleRequest(
        module_code="cm83",
        case_id="test_cm83_run",
        credentials=executions.CredentialsRequest(password="secret"),
    )

    result = executions.run_module(request)

    command = captured["command"]
    assert isinstance(command, list)
    assert "tests/e2e/test_cm83_cupos_oficina.py::test_cm83_run" in command
    assert result.module_code == "CM83"
    assert result.status == "COMPLETO"


def test_execution_rejects_unknown_module():
    request = executions.RunModuleRequest(
        module_code="unknown",
        credentials=executions.CredentialsRequest(),
    )

    with pytest.raises(HTTPException) as exc_info:
        executions.run_module(request)

    assert exc_info.value.status_code == 422


def test_module_cases_are_discovered_without_importing_test_file():
    result = executions.test_cases_for_module("CM83")

    assert [case.case_id for case in result] == ["test_cm83_run"]


def test_execution_rejects_case_from_another_module():
    request = executions.RunModuleRequest(
        module_code="CM83",
        case_id="test_cm14_trazabilidad_tarjetas",
        credentials=executions.CredentialsRequest(),
    )

    with pytest.raises(HTTPException) as exc_info:
        executions.run_module(request)

    assert exc_info.value.status_code == 422


def test_execution_history_survives_store_recreation(tmp_path):
    evidence_root = tmp_path / "evidencias"
    item = ExecutionHistoryItem(
        run_id="20260821_120000_deadbeef",
        module_code="CM35",
        case_id="test_cm35_parametros_costos",
        status="COMPLETO",
        returncode=0,
        evidence_path="evidencias/20260821_120000_deadbeef/CM35",
        timestamp="2026-08-21T12:00:01",
    )

    ExecutionHistoryStore(evidence_root).record(item)
    restored = ExecutionHistoryStore(evidence_root).list(limit=20)

    assert restored == [item]
    assert (evidence_root / item.run_id / "summary.json").exists()


def test_execution_history_ignores_damaged_summary(tmp_path):
    summary = tmp_path / "evidencias" / "broken" / "summary.json"
    summary.parent.mkdir(parents=True)
    summary.write_text("not-json", encoding="utf-8")

    assert ExecutionHistoryStore(tmp_path / "evidencias").list(limit=20) == []


def test_run_ids_are_unique_and_keep_readable_timestamp():
    first = executions._new_run_id()
    second = executions._new_run_id()

    assert first != second
    assert len(first.split("_")) == 3
