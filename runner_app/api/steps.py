"""Endpoints para parseo y ejecucion de pasos desde descripciones."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..execution_jobs import JobCapacityError
from ..execution_models import ExecuteStepsRequest, ParseStepsRequest
from ..readiness import browser_executable_available
from ..step_executor import execute_steps_via_pytest
from ..step_parser import parse_to_dict

router = APIRouter(prefix="/steps")


@router.post("/parse")
def parse_steps(body: ParseStepsRequest):
    """Parsea una descripcion en texto libre a pasos estructurados."""
    return {
        "module_code": body.module_code,
        "steps": parse_to_dict(body.description, body.module_code),
    }


@router.post("/execute")
def execute_steps(body: ExecuteStepsRequest):
    """Ejecuta una secuencia validada contra el CMS real."""
    from .executions import JOB_MANAGER

    if not browser_executable_available():
        raise HTTPException(
            status_code=503,
            detail="Navegador de Playwright no instalado; ejecuta playwright install chromium",
        )
    try:
        with JOB_MANAGER.execution_slot(wait=False):
            return execute_steps_via_pytest(
                [step.model_dump() for step in body.steps],
                body.module_code,
                body.credentials.model_dump(),
                body.test_data.model_dump() if body.test_data else None,
            )
    except JobCapacityError as error:
        raise HTTPException(status_code=429, detail=str(error)) from error
