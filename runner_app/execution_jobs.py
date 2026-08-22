"""Registro en memoria de ejecuciones activas y cancelables."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from datetime import datetime
from threading import Lock

from .execution_models import ExecutionJobResponse, ExecutionJobState, RunModuleResponse


TERMINAL_STATES: set[ExecutionJobState] = {"COMPLETED", "FAILED", "CANCELLED"}


def _now() -> str:
    return datetime.now().isoformat()


@dataclass
class _JobRecord:
    job_id: str
    state: ExecutionJobState
    module_code: str
    case_id: str | None
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    result: RunModuleResponse | None = None
    error: str | None = None
    process: subprocess.Popen[str] | None = None
    cancel_requested: bool = False


class ExecutionJobManager:
    def __init__(self, max_retained_jobs: int = 100) -> None:
        self.max_retained_jobs = max_retained_jobs
        self._jobs: dict[str, _JobRecord] = {}
        self._lock = Lock()

    def create(
        self, job_id: str, module_code: str, case_id: str | None
    ) -> ExecutionJobResponse:
        with self._lock:
            self._discard_old_terminal_jobs()
            record = _JobRecord(
                job_id=job_id,
                state="QUEUED",
                module_code=module_code,
                case_id=case_id,
                created_at=_now(),
            )
            self._jobs[job_id] = record
            return self._snapshot(record)

    def mark_running(self, job_id: str) -> bool:
        with self._lock:
            record = self._jobs[job_id]
            record.started_at = _now()
            if record.cancel_requested:
                record.state = "CANCELLING"
                return False
            record.state = "RUNNING"
            return True

    def bind_process(
        self, job_id: str, process: subprocess.Popen[str]
    ) -> None:
        should_terminate = False
        with self._lock:
            record = self._jobs[job_id]
            record.process = process
            should_terminate = record.cancel_requested
        if should_terminate and process.poll() is None:
            process.terminate()

    def is_cancel_requested(self, job_id: str) -> bool:
        with self._lock:
            return self._jobs[job_id].cancel_requested

    def complete(
        self, job_id: str, result: RunModuleResponse
    ) -> ExecutionJobResponse:
        with self._lock:
            record = self._jobs[job_id]
            record.result = result
            record.process = None
            record.finished_at = _now()
            record.state = (
                "CANCELLED" if result.status == "CANCELLED" else "COMPLETED"
            )
            return self._snapshot(record)

    def fail(self, job_id: str, error: str) -> ExecutionJobResponse:
        with self._lock:
            record = self._jobs[job_id]
            record.process = None
            record.finished_at = _now()
            record.error = error
            record.state = "CANCELLED" if record.cancel_requested else "FAILED"
            return self._snapshot(record)

    def get(self, job_id: str) -> ExecutionJobResponse | None:
        with self._lock:
            record = self._jobs.get(job_id)
            return self._snapshot(record) if record else None

    def cancel(self, job_id: str) -> ExecutionJobResponse | None:
        process: subprocess.Popen[str] | None = None
        with self._lock:
            record = self._jobs.get(job_id)
            if not record:
                return None
            if record.state in TERMINAL_STATES:
                return self._snapshot(record)
            record.cancel_requested = True
            record.state = "CANCELLING"
            process = record.process
            snapshot = self._snapshot(record)
        if process and process.poll() is None:
            process.terminate()
        return snapshot

    def _discard_old_terminal_jobs(self) -> None:
        overflow = len(self._jobs) - self.max_retained_jobs + 1
        if overflow <= 0:
            return
        terminal = [
            record
            for record in self._jobs.values()
            if record.state in TERMINAL_STATES
        ]
        terminal.sort(key=lambda record: record.finished_at or record.created_at)
        for record in terminal[:overflow]:
            self._jobs.pop(record.job_id, None)

    @staticmethod
    def _snapshot(record: _JobRecord) -> ExecutionJobResponse:
        return ExecutionJobResponse(
            job_id=record.job_id,
            state=record.state,
            module_code=record.module_code,
            case_id=record.case_id,
            created_at=record.created_at,
            started_at=record.started_at,
            finished_at=record.finished_at,
            result=record.result,
            error=record.error,
        )
