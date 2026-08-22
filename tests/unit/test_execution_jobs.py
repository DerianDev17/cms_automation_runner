from fastapi import BackgroundTasks
import pytest

from runner_app import execution_runner
from runner_app.api import executions
from runner_app.execution_history import ExecutionHistoryStore
from runner_app.execution_jobs import ExecutionJobManager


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

    def communicate(self) -> tuple[str, str]:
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


def _request(password: str = "") -> executions.RunModuleRequest:
    return executions.RunModuleRequest(
        module_code="CM83",
        case_id="test_cm83_run",
        credentials=executions.CredentialsRequest(password=password),
    )


def test_execution_job_endpoint_queues_background_work(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(executions, "JOB_MANAGER", ExecutionJobManager())
    background_tasks = BackgroundTasks()

    job = executions.create_execution_job(_request(), background_tasks)

    assert job.state == "QUEUED"
    assert job.module_code == "CM83"
    assert len(background_tasks.tasks) == 1


def test_execution_job_completes_and_records_masked_result(monkeypatch, tmp_path):
    fake_process = FakeProcess(stdout="secret\n1 passed in 0.01s")
    manager = ExecutionJobManager()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(executions, "JOB_MANAGER", manager)
    monkeypatch.setattr(
        executions, "HISTORY_STORE", ExecutionHistoryStore(tmp_path / "evidencias")
    )
    monkeypatch.setattr(
        executions.subprocess,
        "Popen",
        lambda *args, **kwargs: fake_process,
    )
    prepared = executions._prepare_or_422(_request(password="secret"))
    manager.create(prepared.run_id, prepared.module_code, prepared.case_id)

    executions._run_job(prepared)

    job = manager.get(prepared.run_id)
    assert job is not None
    assert job.state == "COMPLETED"
    assert job.result is not None
    assert job.result.status == "COMPLETO"
    assert job.result.stdout == "***\n1 passed in 0.01s"
    assert len(executions.HISTORY_STORE.list(limit=10)) == 1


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
