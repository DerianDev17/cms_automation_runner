"""Catalogo de modulos CMS disponibles para automatizacion."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from ..execution_catalog import test_cases_for_module
from ..module_catalog import module_api_data

router = APIRouter()


class ModuleCaseInfo(BaseModel):
    case_id: str
    name: str
    line_number: int


class ModuleCasesResponse(BaseModel):
    module_code: str
    total: int
    cases: list[ModuleCaseInfo]


MODULES_DATA = module_api_data()


@router.get("/modules")
def list_modules(category: str | None = None):
    if category:
        return [m for m in MODULES_DATA if m["category"] == category]
    return MODULES_DATA


@router.get("/modules/{code}")
def get_module(code: str):
    code_upper = code.upper()
    for m in MODULES_DATA:
        if m["code"] == code_upper:
            return m
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail=f"Modulo {code_upper} no encontrado")


@router.get("/modules/{code}/cases")
def get_module_cases(code: str) -> ModuleCasesResponse:
    code_upper = code.upper()
    get_module(code_upper)
    cases = [ModuleCaseInfo(**vars(case)) for case in test_cases_for_module(code_upper)]
    return ModuleCasesResponse(
        module_code=code_upper,
        total=len(cases),
        cases=cases,
    )
