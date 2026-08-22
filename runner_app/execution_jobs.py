"""Registro en memoria de ejecuciones activas y cancelables."""

from __future__ import annotations

import json
import logging
import subprocess
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from threading import Condition

from .execution_models import ExecutionJobResponse, ExecutionJobState, RunModuleResponse
from .process_control import terminate_process_tree


TERMINAL_STATES: set[ExecutionJobState] = {"COMPLETED", "FAILED", "CANCELLED"}
ProcessTerminator = Callable[[subprocess.Popen[str]], None]
logger = logging.getLogger(__name__)
RESTART_ERROR = "Ejecucion interrumpida por reinicio del servicio"


class JobCapacityError(RuntimeError):
    """La cola o los espacios de ejecucion alcanzaron su limite."""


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
    def __init__(
        self,
        max_retained_jobs: int = 100,
        *,
        max_concurrent_jobs: int = 2,
        max_pending_jobs: int = 10,
        process_terminator: ProcessTerminator = terminate_process_tree,
        state_path: str | Path | None = None,
    ) -> None:
        if max_concurrent_jobs < 1 or max_pending_jobs < max_concurrent_jobs:
            raise ValueError("Limites de ejecucion no validos")
        self.max_retained_jobs = max_retained_jobs
        self.max_concurrent_jobs = max_concurrent_jobs
        self.max_pending_jobs = max_pending_jobs
        self.process_terminator = process_terminator
        self.state_path = Path(state_path) if state_path is not None else None
        self._jobs: dict[str, _JobRecord] = {}
        self._condition = Condition()
        self._active_executions = 0
        self._restore_jobs()

    def create(
        self, job_id: str, module_code: str, case_id: str | None
    ) -> ExecutionJobResponse:
        with self._condition:
            self._discard_old_terminal_jobs()
            pending_jobs = sum(
                record.state not in TERMINAL_STATES
                for record in self._jobs.values()
            )
            if pending_jobs >= self.max_pending_jobs:
                raise JobCapacityError(
                    "La cola de ejecuciones esta llena; intenta nuevamente mas tarde"
                )
            record = _JobRecord(
                job_id=job_id,
                state="QUEUED",
                module_code=module_code,
                case_id=case_id,
                created_at=_now(),
            )
            self._jobs[job_id] = record
            self._persist_jobs()
            return self._snapshot(record)

    def mark_running(self, job_id: str) -> bool:
        with self._condition:
            record = self._jobs[job_id]
            record.started_at = _now()
            if record.cancel_requested:
                record.state = "CANCELLING"
                self._persist_jobs()
                return False
            record.state = "RUNNING"
            self._persist_jobs()
            return True

    def bind_process(
        self, job_id: str, process: subprocess.Popen[str]
    ) -> None:
        should_terminate = False
        with self._condition:
            record = self._jobs[job_id]
            record.process = process
            should_terminate = record.cancel_requested
        if should_terminate and process.poll() is None:
            self.process_terminator(process)

    def is_cancel_requested(self, job_id: str) -> bool:
        with self._condition:
            return self._jobs[job_id].cancel_requested

    def complete(
        self, job_id: str, result: RunModuleResponse
    ) -> ExecutionJobResponse:
        with self._condition:
            record = self._jobs[job_id]
            record.result = result
            record.process = None
            record.finished_at = _now()
            if result.status == "CANCELLED":
                record.state = "CANCELLED"
            elif result.status == "COMPLETO":
                record.state = "COMPLETED"
            else:
                record.state = "FAILED"
            self._persist_jobs()
            return self._snapshot(record)

    def fail(self, job_id: str, error: str) -> ExecutionJobResponse:
        with self._condition:
            record = self._jobs[job_id]
            record.process = None
            record.finished_at = _now()
            record.error = error
            record.state = "CANCELLED" if record.cancel_requested else "FAILED"
            self._persist_jobs()
            return self._snapshot(record)

    def get(self, job_id: str) -> ExecutionJobResponse | None:
        with self._condition:
            record = self._jobs.get(job_id)
            return self._snapshot(record) if record else None

    def cancel(self, job_id: str) -> ExecutionJobResponse | None:
        process: subprocess.Popen[str] | None = None
        with self._condition:
            record = self._jobs.get(job_id)
            if not record:
                return None
            if record.state in TERMINAL_STATES:
                return self._snapshot(record)
            record.cancel_requested = True
            record.state = "CANCELLING"
            process = record.process
            snapshot = self._snapshot(record)
            self._persist_jobs()
            self._condition.notify_all()
        if process and process.poll() is None:
            self.process_terminator(process)
        return snapshot

    @contextmanager
    def execution_slot(
        self,
        job_id: str | None = None,
        *,
        wait: bool = True,
    ) -> Iterator[bool]:
        """Reserva capacidad y despierta una espera si el trabajo fue cancelado."""
        acquired = False
        with self._condition:
            while self._active_executions >= self.max_concurrent_jobs:
                if job_id and self._jobs[job_id].cancel_requested:
                    break
                if not wait:
                    raise JobCapacityError(
                        "Se alcanzo el limite de ejecuciones simultaneas"
                    )
                self._condition.wait()
            else:
                if not job_id or not self._jobs[job_id].cancel_requested:
                    self._active_executions += 1
                    acquired = True

        try:
            yield acquired
        finally:
            if acquired:
                with self._condition:
                    self._active_executions -= 1
                    self._condition.notify_all()

    def terminate(self, process: subprocess.Popen[str]) -> None:
        self.process_terminator(process)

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

    def _restore_jobs(self) -> None:
        if self.state_path is None or not self.state_path.exists():
            return
        try:
            payload = json.loads(self.state_path.read_text(encoding="utf-8"))
            raw_jobs = payload.get("jobs", []) if isinstance(payload, dict) else []
            restored = [ExecutionJobResponse.model_validate(item) for item in raw_jobs]
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            logger.warning("No se pudo restaurar el estado de ejecuciones", exc_info=True)
            return

        recovered_interrupted = False
        for job in restored[-self.max_retained_jobs:]:
            state = job.state
            error = job.error
            finished_at = job.finished_at
            if state not in TERMINAL_STATES:
                state = "FAILED"
                error = RESTART_ERROR
                finished_at = _now()
                recovered_interrupted = True
            self._jobs[job.job_id] = _JobRecord(
                job_id=job.job_id,
                state=state,
                module_code=job.module_code,
                case_id=job.case_id,
                created_at=job.created_at,
                started_at=job.started_at,
                finished_at=finished_at,
                result=job.result,
                error=error,
            )
        if recovered_interrupted:
            self._persist_jobs()

    def _persist_jobs(self) -> None:
        if self.state_path is None:
            return
        payload = {
            "version": 1,
            "jobs": [
                self._snapshot(record).model_dump(mode="json")
                for record in self._jobs.values()
            ],
        }
        temporary_path = self.state_path.with_suffix(
            f"{self.state_path.suffix}.tmp"
        )
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary_path.replace(self.state_path)
        except OSError:
            logger.exception("No se pudo persistir el estado de ejecuciones")
            temporary_path.unlink(missing_ok=True)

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
