"""Endpoints para gestion de datos de prueba (CSV fixtures)."""

from __future__ import annotations

import csv
import shutil

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..paths import TEST_DATA_ROOT

router = APIRouter()

DATA_DIR = TEST_DATA_ROOT


@router.get("/data/modules")
def list_data_modules():
    if not DATA_DIR.exists():
        return []
    modules = []
    for f in sorted(DATA_DIR.iterdir()):
        if f.suffix == ".csv" and not f.name.endswith(" example"):
            modules.append(f.stem)
    return modules


@router.get("/data/{module_name}")
def get_data(module_name: str):
    csv_path = DATA_DIR / f"{module_name}.csv"
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail=f"No hay fixture para {module_name}")
    rows = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append({k.strip(): v.strip() for k, v in row.items() if k})
    return {"module": module_name, "columns": list(rows[0].keys()) if rows else [], "rows": rows}


@router.post("/data/upload/{module_name}")
def upload_data(module_name: str, file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Debe subir un archivo .csv")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dest = DATA_DIR / f"{module_name}.csv"
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    return {"message": f"Fixture {module_name}.csv guardado correctamente", "path": str(dest)}
