"""Endpoint para carga y preview de archivos Excel."""

from __future__ import annotations

import shutil
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

router = APIRouter(prefix="/excel")


@router.post("/preview")
async def preview_excel(excel_file: UploadFile = File(...)):
    if not excel_file.filename or not excel_file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Debe subir un archivo .xlsx")

    upload_dir = Path("evidencias") / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / Path(excel_file.filename).name
    with dest.open("wb") as f:
        shutil.copyfileobj(excel_file.file, f)

    try:
        from ..excel_loader import load_excel_cases
        from ..execution_catalog import build_execution_plan

        cases_raw = load_excel_cases(dest)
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
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error procesando Excel: {str(e)}")
