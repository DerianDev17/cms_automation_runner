"""Endpoint para parsear Excel de datos de prueba (tarjetas, cuentas, cedulas)."""

from __future__ import annotations

import shutil
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

router = APIRouter(prefix="/testdata")


@router.post("/parse")
async def parse_test_data(excel_file: UploadFile = File(...)):
    """Sube un Excel con datos de prueba y extrae tarjetas, cuentas, cedulas."""
    if not excel_file.filename or not excel_file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Debe subir un archivo .xlsx")

    upload_dir = Path("evidencias") / "testdata"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / Path(excel_file.filename).name
    with dest.open("wb") as f:
        shutil.copyfileobj(excel_file.file, f)

    try:
        from openpyxl import load_workbook

        wb = load_workbook(dest, read_only=True, data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        wb.close()

        if not rows:
            raise ValueError("Excel vacio")

        headers = [str(h).lower().strip() if h else "" for h in rows[0]]

        cards = set()
        accounts = set()
        clients = set()
        rows_data = []

        for row in rows[1:]:
            row_dict = {}
            for i, h in enumerate(headers):
                if h and i < len(row) and row[i] is not None:
                    val = str(row[i]).strip()
                    row_dict[h] = val
                    # Detectar columnas relevantes
                    if h in ("card_number", "tarjeta", "numero_tarjeta", "nro_tarjeta"):
                        if val and val.isdigit() and len(val) >= 14:
                            cards.add(val)
                    elif h in ("cuenta", "nro_cuenta", "numero_cuenta", "identificacion", "cedula"):
                        if val and val.isdigit():
                            if len(val) <= 12:
                                accounts.add(val)
                            else:
                                clients.add(val)
                    elif h in ("tipo", "tipo_cuenta"):
                        pass
            if row_dict:
                rows_data.append(row_dict)

        return {
            "filename": excel_file.filename,
            "columns": headers,
            "total_rows": len(rows_data),
            "cards": sorted(list(cards)),
            "accounts": sorted(list(accounts)),
            "clients": sorted(list(clients)),
            "preview": rows_data[:5],
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error parseando Excel: {str(e)}")
