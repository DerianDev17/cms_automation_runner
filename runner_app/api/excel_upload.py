"""Endpoint para carga y preview de archivos Excel."""

from __future__ import annotations

import shutil
from tempfile import TemporaryDirectory
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

router = APIRouter(prefix="/excel")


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
            with destination.open("wb") as destination_file:
                shutil.copyfileobj(excel_file.file, destination_file)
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
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Error procesando Excel: {error}",
        ) from error
    finally:
        excel_file.file.close()
