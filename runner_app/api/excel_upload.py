"""Endpoint para carga y preview de archivos Excel."""

from __future__ import annotations

import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..uploads import UploadValidationError, copy_upload_to_path, validate_xlsx_archive

router = APIRouter(prefix="/excel")
logger = logging.getLogger(__name__)


@router.post("/preview")
def preview_excel(excel_file: UploadFile = File(...)) -> dict[str, object]:
    if not excel_file.filename or not excel_file.filename.lower().endswith(".xlsx"):
        excel_file.file.close()
        raise HTTPException(status_code=400, detail="Debe subir un archivo .xlsx")

    try:
        from ..excel_loader import load_excel_cases
        from ..execution_catalog import build_execution_plan

        with TemporaryDirectory(prefix="cms-runner-excel-") as temporary_dir:
            destination = Path(temporary_dir) / Path(excel_file.filename).name
            copy_upload_to_path(excel_file, destination)
            validate_xlsx_archive(destination)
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
    finally:
        excel_file.file.close()
