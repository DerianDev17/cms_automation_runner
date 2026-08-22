"""Endpoints para gestion de datos de prueba (CSV fixtures)."""

from __future__ import annotations

import csv
import re
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..paths import TEST_DATA_ROOT
from ..uploads import UploadValidationError, copy_upload_to_path, replace_file_atomically

router = APIRouter()

DATA_DIR = TEST_DATA_ROOT
MODULE_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,31}$")
MAX_CSV_ROWS = 50_000


def _fixture_path(module_name: str) -> Path:
    if not MODULE_NAME_PATTERN.fullmatch(module_name):
        raise HTTPException(status_code=400, detail="Nombre de modulo no valido")
    return DATA_DIR / f"{module_name.lower()}.csv"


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
    csv_path = _fixture_path(module_name)
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail=f"No hay fixture para {module_name}")
    rows = []
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append({k.strip(): v.strip() for k, v in row.items() if k})
    return {"module": module_name, "columns": list(rows[0].keys()) if rows else [], "rows": rows}


@router.post("/data/upload/{module_name}")
def upload_data(module_name: str, file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        file.file.close()
        raise HTTPException(status_code=400, detail="Debe subir un archivo .csv")
    temporary: Path | None = None
    try:
        destination = _fixture_path(module_name)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        temporary = DATA_DIR / f".{destination.name}.{uuid4().hex}.upload"
        copy_upload_to_path(file, temporary)
        _validate_csv(temporary)
        replace_file_atomically(temporary, destination)
        return {
            "message": f"Fixture {destination.name} guardado correctamente",
            "path": str(destination),
        }
    except UploadValidationError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from error
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        file.file.close()


def _validate_csv(path: Path) -> None:
    try:
        with path.open(newline="", encoding="utf-8-sig") as csv_file:
            reader = csv.reader(csv_file)
            headers = next(reader, None)
            for row_number, _row in enumerate(reader, start=1):
                if row_number > MAX_CSV_ROWS:
                    raise UploadValidationError(
                        f"El CSV supera el limite de {MAX_CSV_ROWS} filas",
                        status_code=413,
                    )
    except UnicodeDecodeError as error:
        raise UploadValidationError("El CSV debe estar codificado en UTF-8") from error

    if not headers or not any(header.strip() for header in headers):
        raise UploadValidationError("El CSV debe incluir una fila de encabezados")
