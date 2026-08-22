from threading import Thread

import pytest
from fastapi import BackgroundTasks

from runner_app import execution_runner
from runner_app.api import executions
from runner_app.execution_history import ExecutionHistoryStore
from runner_app.execution_jobs import ExecutionJobManager, JobCapacityError
from runner_app.execution_jobs import RESTART_ERROR
from runner_app.execution_models import RunModuleResponse
from runner_app.process_control import process_group_options


class FakeProcess:
    def __init__(self, stdout: str = "1 passed in 0.01s") -> None:
        self.stdout = stdout
        self.stderr = ""
        self.returncode: int | None = None
        self.was_terminated = False

    def poll(self) -> int | None:
        return self.returncode

    def terminate(self) -> None:
        self.was_terminated = True
        self.returncode = -15

    def communicate(self, timeout: int | None = None) -> tuple[str, str]:
        if self.returncode is None:
            self.returncode = 0
        return self.stdout, self.stderr


@pytest.fixture(autouse=True)
def isolated_execution_root(monkeypatch, tmp_path):
    evidence_root = tmp_path / "evidencias"
    monkeypatch.setattr(execution_runner, "EVIDENCE_ROOT", evidence_root)
    monkeypatch.setattr(
        executions,
        "HISTORY_STORE",
        ExecutionHistoryStore(evidence_root),
    )
    monkeypatch.setattr(executions, "browser_executable_available", lambda: True)


def _request(password: str = "") -> executions.RunModuleRequest:
    return executions.RunModuleRequest(
        module_code="CM83",
        case_id="test_cm83_run",
        credentials=executions.CredentialsRequest(
            username="qa-user",
            password=password or "qa-password",
            office="0001",
        ),
    )


def test_execution_job_endpoint_queues_background_work(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(executions, "JOB_MANAGER", ExecutionJobManager())
    background_tasks = BackgroundTasks()

    job = executions.create_execution_job(_request(), background_tasks)

    assert job.state == "QUEUED"
    assert job.module_code == "CM83"
    assert len(background_tasks.tasks) == 1
    assert not (tmp_path / "evidencias" / job.job_id).exists()


def test_execution_job_completes_and_records_masked_result(monkeypatch, tmp_path):
    fake_process = FakeProcess(stdout="qa-user secret\n1 passed in 0.01s")
    process_options: dict[str, object] = {}
    manager = ExecutionJobManager()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(executions, "JOB_MANAGER", manager)
    monkeypatch.setattr(
        executions, "HISTORY_STORE", ExecutionHistoryStore(tmp_path / "evidencias")
    )
    def fake_popen(*args, **kwargs):
        process_options.update(kwargs)
        return fake_process

    monkeypatch.setattr(executions.subprocess, "Popen", fake_popen)
    prepared = executions._prepare_or_422(_request(password="secret"))
    manager.create(prepared.run_id, prepared.module_code, prepared.case_id)

    executions._run_job(prepared)

    job = manager.get(prepared.run_id)
    assert job is not None
    assert job.state == "COMPLETED"
    assert job.result is not None
    assert job.result.status == "COMPLETO"
    assert job.result.stdout == "*** ***\n1 passed in 0.01s"
    assert len(executions.HISTORY_STORE.list(limit=10)) == 1
    assert all(process_options[key] == value for key, value in process_group_options().items())


def test_execution_response_is_bounded_and_full_evidence_is_redacted(monkeypatch, tmp_path):
    card_number = "4111111111111111"
    long_output = f"qa-user {card_number} " + ("x" * 20_000) + " 1 passed in 0.01s"
    fake_process = FakeProcess(stdout=long_output)
    manager = ExecutionJobManager()
    monkeypatch.setattr(executions, "JOB_MANAGER", manager)
    monkeypatch.setattr(executions.subprocess, "Popen", lambda *args, **kwargs: fake_process)
    prepared = executions._prepare_or_422(
        executions.RunModuleRequest(
            module_code="CM83",
            case_id="test_cm83_run",
            credentials=executions.CredentialsRequest(
                username="qa-user", password="qa-password", office="0001"
            ),
            test_cards=card_number,
        )
    )
    manager.create(prepared.run_id, prepared.module_code, prepared.case_id)

    executions._run_job(prepared)

    job = manager.get(prepared.run_id)
    evidence_output = (prepared.evidence_dir / "pytest_stdout.txt").read_text(
        encoding="utf-8"
    )
    assert job is not None and job.result is not None
    assert len(job.result.stdout) <= execution_runner.MAX_API_OUTPUT_CHARS
    assert "salida truncada" in job.result.stdout
    assert len(evidence_output) > execution_runner.MAX_API_OUTPUT_CHARS
    assert "qa-user" not in evidence_output
    assert card_number not in evidence_output


def test_active_execution_job_terminates_process_when_cancelled():
    manager = ExecutionJobManager()
    process = FakeProcess()
    manager.create("run-1", "CM83", None)
    assert manager.mark_running("run-1") is True
    manager.bind_process("run-1", process)  # type: ignore[arg-type]

    job = manager.cancel("run-1")

    assert job is not None
    assert job.state == "CANCELLING"
    assert process.was_terminated is True


def test_queued_execution_job_finishes_as_cancelled(monkeypatch, tmp_path):
    manager = ExecutionJobManager()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(executions, "JOB_MANAGER", manager)
    monkeypatch.setattr(
        executions, "HISTORY_STORE", ExecutionHistoryStore(tmp_path / "evidencias")
    )
    prepared = executions._prepare_or_422(_request())
    manager.create(prepared.run_id, prepared.module_code, prepared.case_id)
    manager.cancel(prepared.run_id)

    executions._run_job(prepared)

    job = manager.get(prepared.run_id)
    assert job is not None
    assert job.state == "CANCELLED"
    assert job.result is not None
    assert job.result.status == "CANCELLED"
    assert job.result.returncode == -1


def test_cancel_execution_job_rejects_unknown_id(monkeypatch):
    monkeypatch.setattr(executions, "JOB_MANAGER", ExecutionJobManager())

    with pytest.raises(executions.HTTPException) as exc_info:
        executions.cancel_execution_job("missing")

    assert exc_info.value.status_code == 404


def test_failed_test_marks_job_as_failed(monkeypatch, tmp_path):
    fake_process = FakeProcess(stdout="1 failed in 0.01s")
    fake_process.returncode = 1
    manager = ExecutionJobManager()
    monkeypatch.setattr(executions, "JOB_MANAGER", manager)
    monkeypatch.setattr(executions.subprocess, "Popen", lambda *args, **kwargs: fake_process)
    prepared = executions._prepare_or_422(_request())
    manager.create(prepared.run_id, prepared.module_code, prepared.case_id)

    executions._run_job(prepared)

    job = manager.get(prepared.run_id)
    assert job is not None
    assert job.state == "FAILED"
    assert job.result is not None
    assert job.result.status != "COMPLETO"


def test_job_manager_rejects_work_when_queue_is_full():
    manager = ExecutionJobManager(max_concurrent_jobs=1, max_pending_jobs=2)
    manager.create("run-1", "CM83", None)
    manager.create("run-2", "CM83", None)

    with pytest.raises(JobCapacityError):
        manager.create("run-3", "CM83", None)


def test_execution_job_endpoint_returns_429_when_queue_is_full(monkeypatch):
    manager = ExecutionJobManager(max_concurrent_jobs=1, max_pending_jobs=1)
    manager.create("existing", "CM83", None)
    monkeypatch.setattr(executions, "JOB_MANAGER", manager)
    background_tasks = BackgroundTasks()

    with pytest.raises(executions.HTTPException) as exc_info:
        executions.create_execution_job(_request(), background_tasks)

    assert exc_info.value.status_code == 429
    assert background_tasks.tasks == []


def test_execution_job_rejects_missing_playwright_browser(monkeypatch):
    monkeypatch.setattr(executions, "browser_executable_available", lambda: False)
    background_tasks = BackgroundTasks()

    with pytest.raises(executions.HTTPException) as exc_info:
        executions.create_execution_job(_request(), background_tasks)

    assert exc_info.value.status_code == 503
    assert "playwright install chromium" in str(exc_info.value.detail)
    assert background_tasks.tasks == []


def test_execution_slot_rejects_immediate_work_at_concurrency_limit():
    manager = ExecutionJobManager(max_concurrent_jobs=1, max_pending_jobs=1)

    with manager.execution_slot():
        with pytest.raises(JobCapacityError):
            with manager.execution_slot(wait=False):
                pass


def test_execution_timeout_terminates_process_tree_and_records_failure(monkeypatch, tmp_path):
    class TimeoutProcess(FakeProcess):
        def communicate(self, timeout: int | None = None) -> tuple[str, str]:
            if timeout is not None:
                raise execution_runner.subprocess.TimeoutExpired("pytest", timeout)
            return super().communicate()

    fake_process = TimeoutProcess()
    manager = ExecutionJobManager()
    monkeypatch.setattr(executions, "JOB_MANAGER", manager)
    monkeypatch.setattr(executions.subprocess, "Popen", lambda *args, **kwargs: fake_process)
    prepared = executions._prepare_or_422(_request())
    manager.create(prepared.run_id, prepared.module_code, prepared.case_id)

    executions._run_job(prepared)

    job = manager.get(prepared.run_id)
    assert fake_process.was_terminated is True
    assert job is not None
    assert job.state == "FAILED"
    assert job.result is not None
    assert job.result.status == "TIMEOUT"
    assert "tiempo maximo" in job.result.stderr


def test_cancelling_queued_job_releases_its_wait_without_a_free_slot():
    manager = ExecutionJobManager(max_concurrent_jobs=1, max_pending_jobs=2)
    manager.create("queued", "CM83", None)
    acquired_result: list[bool] = []

    def wait_for_slot():
        with manager.execution_slot("queued") as acquired:
            acquired_result.append(acquired)

    with manager.execution_slot():
        worker = Thread(target=wait_for_slot)
        worker.start()
        manager.cancel("queued")
        worker.join(timeout=1)

    assert worker.is_alive() is False
    assert acquired_result == [False]


def test_interrupted_job_is_recovered_as_failed_after_restart(tmp_path):
    state_path = tmp_path / "runtime" / "jobs.json"
    manager = ExecutionJobManager(state_path=state_path)
    manager.create("run-1", "CM35", "test_cm35_parametros_costos")
    manager.mark_running("run-1")

    restored_manager = ExecutionJobManager(state_path=state_path)
    restored = restored_manager.get("run-1")

    assert restored is not None
    assert restored.state == "FAILED"
    assert restored.finished_at is not None
    assert restored.error == RESTART_ERROR


def test_completed_job_survives_manager_recreation(tmp_path):
    state_path = tmp_path / "runtime" / "jobs.json"
    manager = ExecutionJobManager(state_path=state_path)
    manager.create("run-2", "CM35", None)
    manager.mark_running("run-2")
    manager.complete(
        "run-2",
        RunModuleResponse(
            run_id="run-2",
            module_code="CM35",
            status="COMPLETO",
            returncode=0,
            stdout="ok",
            stderr="",
            timestamp="2026-08-22T10:00:00",
        ),
    )

    restored = ExecutionJobManager(state_path=state_path).get("run-2")

    assert restored is not None
    assert restored.state == "COMPLETED"
    assert restored.result is not None
    assert restored.result.status == "COMPLETO"
