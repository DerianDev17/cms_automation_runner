"""Endpoint para carga y preview de archivos Excel."""

from __future__ import annotations

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..uploads import UploadValidationError, staged_xlsx_upload

router = APIRouter(prefix="/excel")
logger = logging.getLogger(__name__)


@router.post("/preview")
def preview_excel(excel_file: UploadFile = File(...)) -> dict[str, object]:
    try:
        from ..excel_loader import load_excel_cases
        from ..execution_catalog import build_execution_plan

        with staged_xlsx_upload(excel_file, prefix="cms-runner-excel-") as destination:
            cases_raw = load_excel_cases(destination)
            plan = build_execution_plan(cases_raw)

        result_cases = []
        for case, target in plan:
            result_cases.append({
                "identifier": case.identifier,
                "module": case.module,
                "name": case.name,
                "description": case.description,
                "implemented": target.implemented,
                "reason": target.reason,
            })

        return {
            "total": len(result_cases),
            "automated": sum(1 for c in result_cases if c["implemented"]),
            "cases": result_cases,
        }
    except UploadValidationError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        logger.exception("No se pudo procesar el Excel cargado")
        raise HTTPException(
            status_code=500,
            detail="No se pudo procesar el Excel",
        ) from error
