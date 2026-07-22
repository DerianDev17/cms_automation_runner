"""Endpoint para consultar los pasos de validacion del manual CMS."""

from __future__ import annotations

from fastapi import APIRouter

from .validations_data import get_validation, list_validations

router = APIRouter(prefix="/validations")


@router.get("")
def list_all():
    return list_validations()


@router.get("/{module_code}")
def get_one(module_code: str):
    import json
    data = get_validation(module_code)
    from fastapi import HTTPException
    if data is None:
        raise HTTPException(status_code=404, detail=f"No hay validacion para {module_code}")
    return {"code": module_code.upper(), **data}
