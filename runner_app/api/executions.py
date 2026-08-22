"""Endpoints de ejecucion de pruebas individuales o por modulo."""

from __future__ import annotations

import subprocess
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, status

from ..execution_catalog import test_cases_for_module
from ..execution_history import ExecutionHistoryItem, ExecutionHistoryStore
from ..execution_jobs import ExecutionJobManager
from ..execution_models import (
    CredentialsRequest,
    ExecutionJobResponse,
    RunModuleRequest,
    RunModuleResponse,
)
from ..execution_runner import (
    ExecutionValidationError,
    PreparedExecution,
    cancel_prepared_execution,
    new_run_id,
    prepare_execution,
    run_cancellable_execution,
    run_prepared_execution,
)

router = APIRouter()

HISTORY_STORE = ExecutionHistoryStore()
JOB_MANAGER = ExecutionJobManager()


def _new_run_id() -> str:
    return new_run_id()


def _prepare_or_422(req: RunModuleRequest) -> PreparedExecution:
    try:
        return prepare_execution(req)
    except ExecutionValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/executions/history")
def get_history(
    limit: Annotated[int, Query(ge=1, le=200)] = 20,
) -> list[ExecutionHistoryItem]:
    return HISTORY_STORE.list(limit)


@router.post("/executions/run")
def run_module(req: RunModuleRequest) -> RunModuleResponse:
    prepared = _prepare_or_422(req)
    return run_prepared_execution(
        prepared,
        history_store=HISTORY_STORE,
        command_runner=subprocess.run,
    )


def _run_job(prepared: PreparedExecution) -> None:
    if not JOB_MANAGER.mark_running(prepared.run_id):
        result = cancel_prepared_execution(
            prepared,
            history_store=HISTORY_STORE,
        )
        JOB_MANAGER.complete(prepared.run_id, result)
        return

    try:
        result = run_cancellable_execution(
            prepared,
            history_store=HISTORY_STORE,
            process_factory=subprocess.Popen,
            on_process=lambda process: JOB_MANAGER.bind_process(
                prepared.run_id, process
            ),
            is_cancel_requested=lambda: JOB_MANAGER.is_cancel_requested(
                prepared.run_id
            ),
        )
    except Exception as exc:
        JOB_MANAGER.fail(prepared.run_id, str(exc))
        return
    JOB_MANAGER.complete(prepared.run_id, result)


@router.post(
    "/executions/jobs",
    response_model=ExecutionJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def create_execution_job(
    req: RunModuleRequest, background_tasks: BackgroundTasks
) -> ExecutionJobResponse:
    prepared = _prepare_or_422(req)
    job = JOB_MANAGER.create(
        prepared.run_id,
        prepared.module_code,
        prepared.case_id,
    )
    background_tasks.add_task(_run_job, prepared)
    return job


@router.get("/executions/jobs/{job_id}")
def get_execution_job(job_id: str) -> ExecutionJobResponse:
    job = JOB_MANAGER.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Ejecucion no encontrada")
    return job


@router.delete("/executions/jobs/{job_id}")
def cancel_execution_job(job_id: str) -> ExecutionJobResponse:
    job = JOB_MANAGER.cancel(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Ejecucion no encontrada")
    return job


@router.post("/executions/run-batch")
def run_batch(modules: list[RunModuleRequest]) -> dict[str, object]:
    results: list[RunModuleResponse | dict[str, str]] = []
    for module in modules:
        try:
            results.append(run_module(module))
        except HTTPException as exc:
            results.append(
                {
                    "module_code": module.module_code,
                    "status": "ERROR",
                    "error": str(exc.detail),
                }
            )
        except Exception as exc:
            results.append(
                {
                    "module_code": module.module_code,
                    "status": "ERROR",
                    "error": str(exc),
                }
            )
    return {"total": len(modules), "results": results}
