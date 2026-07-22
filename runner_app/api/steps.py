"""Endpoints para parseo y ejecucion de pasos desde descripciones."""

from __future__ import annotations

from fastapi import APIRouter

from runner_app.step_parser import parse_to_dict
from runner_app.step_executor import execute_steps_via_pytest

router = APIRouter(prefix="/steps")


@router.post("/parse")
def parse_steps(body: dict):
    """Parsea una descripcion en texto libre a pasos estructurados."""
    description = body.get("description", "")
    module_code = body.get("module_code", "")
    return {"module_code": module_code, "steps": parse_to_dict(description, module_code)}


@router.post("/execute")
def execute_steps(body: dict):
    """Ejecuta pasos parseados contra el CMS real.
    Body: {steps, module_code, credentials, test_data}
    """
    steps = body.get("steps", [])
    module_code = body.get("module_code", "")
    credentials = body.get("credentials", {})
    test_data = body.get("test_data")
    result = execute_steps_via_pytest(steps, module_code, credentials, test_data)
    return result
