from io import BytesIO

import pytest
from fastapi import BackgroundTasks, HTTPException, UploadFile

from runner_app import __main__ as runner_main
from runner_app.api import evidence, excel_upload, executions
from runner_app import excel_loader, execution_catalog, execution_runner, uploads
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


def test_runner_cli_rejects_public_host_without_token(monkeypatch):
    monkeypatch.delenv("CMS_RUNNER_API_TOKEN", raising=False)

    with pytest.raises(SystemExit):
        runner_main.main(["--host", "0.0.0.0"])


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


def test_evidence_list_rejects_root_alias(monkeypatch, tmp_path):
    evidence_root = tmp_path / "evidencias"
    first_run = evidence_root / "run-1"
    second_run = evidence_root / "run-2"
    first_run.mkdir(parents=True)
    second_run.mkdir(parents=True)
    (first_run / "first.txt").write_text("first", encoding="utf-8")
    (second_run / "second.txt").write_text("second", encoding="utf-8")
    monkeypatch.setattr(evidence, "EVIDENCE_ROOT", evidence_root)

    with pytest.raises(HTTPException) as exc_info:
        evidence.list_evidence(".")

    assert exc_info.value.status_code == 404


def test_html_evidence_is_downloaded_instead_of_rendered(monkeypatch, tmp_path):
    evidence_root = tmp_path / "evidencias"
    report = evidence_root / "run-1" / "CM35" / "pytest_report.html"
    report.parent.mkdir(parents=True)
    report.write_text("<script>alert('unsafe')</script>", encoding="utf-8")
    monkeypatch.setattr(evidence, "EVIDENCE_ROOT", evidence_root)

    response = evidence.serve_evidence_file("run-1/CM35/pytest_report.html")

    assert response.media_type == "text/html"
    assert response.headers["content-disposition"].startswith("attachment;")


def test_execution_uses_server_catalog_instead_of_client_path(monkeypatch, tmp_path):
    captured: dict[str, object] = {}

    class FakeProcess:
        returncode = 0

        def communicate(self, timeout=None):
            return "1 passed in 0.01s", ""

    def fake_popen(command: list[str], **kwargs: object):
        captured["command"] = command
        captured["cwd"] = kwargs.get("cwd")
        return FakeProcess()

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(executions.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(execution_runner, "EVIDENCE_ROOT", tmp_path / "evidencias")
    monkeypatch.setattr(
        executions,
        "HISTORY_STORE",
        ExecutionHistoryStore(tmp_path / "evidencias"),
    )
    manager = executions.ExecutionJobManager()
    monkeypatch.setattr(executions, "JOB_MANAGER", manager)
    request = executions.RunModuleRequest(
        module_code="cm83",
        case_id="test_cm83_run",
        credentials=executions.CredentialsRequest(
            username="qa-user",
            password="secret",
            office="0001",
        ),
    )

    prepared = executions._prepare_or_422(request)
    manager.create(prepared.run_id, prepared.module_code, prepared.case_id)
    executions._run_job(prepared)
    job = manager.get(prepared.run_id)

    command = captured["command"]
    assert isinstance(command, list)
    assert "tests/e2e/test_cm83_cupos_oficina.py::test_cm83_run" in command
    assert captured["cwd"] == str(execution_catalog.PROJECT_ROOT)
    assert job is not None and job.result is not None
    assert job.result.module_code == "CM83"
    assert job.result.status == "COMPLETO"


def test_execution_rejects_unknown_module():
    request = executions.RunModuleRequest(
        module_code="unknown",
        credentials=executions.CredentialsRequest(
            username="qa-user", password="qa-password", office="0001"
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        executions.create_execution_job(request, BackgroundTasks())

    assert exc_info.value.status_code == 422


def test_module_cases_are_discovered_without_importing_test_file():
    result = executions.test_cases_for_module("CM83")

    assert [case.case_id for case in result] == ["test_cm83_run"]


def test_execution_rejects_case_from_another_module():
    request = executions.RunModuleRequest(
        module_code="CM83",
        case_id="test_cm14_trazabilidad_tarjetas",
        credentials=executions.CredentialsRequest(
            username="qa-user", password="qa-password", office="0001"
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        executions.create_execution_job(request, BackgroundTasks())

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


def test_excel_preview_uses_temporary_file_and_removes_it(monkeypatch):
    captured_path = None

    def fake_load_excel_cases(path):
        nonlocal captured_path
        captured_path = path
        assert path.name == "plan.xlsx"
        assert path.read_bytes() == b"xlsx-content"
        return []

    monkeypatch.setattr(excel_loader, "load_excel_cases", fake_load_excel_cases)
    monkeypatch.setattr(execution_catalog, "build_execution_plan", lambda cases: [])
    monkeypatch.setattr(uploads, "validate_xlsx_archive", lambda path: None)
    upload = UploadFile(filename="plan.xlsx", file=BytesIO(b"xlsx-content"))

    result = excel_upload.preview_excel(upload)

    assert result == {"total": 0, "automated": 0, "cases": []}
    assert captured_path is not None
    assert not captured_path.exists()
    assert upload.file.closed


def test_excel_preview_rejects_non_xlsx_file():
    upload = UploadFile(filename="plan.csv", file=BytesIO(b"csv"))

    with pytest.raises(HTTPException) as exc_info:
        excel_upload.preview_excel(upload)

    assert exc_info.value.status_code == 400
    assert upload.file.closed
