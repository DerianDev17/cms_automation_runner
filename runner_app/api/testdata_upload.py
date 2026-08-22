"""Endpoint para parsear Excel de datos de prueba (tarjetas, cuentas, cedulas)."""

from __future__ import annotations

import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..uploads import UploadValidationError, copy_upload_to_path, validate_xlsx_archive

router = APIRouter(prefix="/testdata")
logger = logging.getLogger(__name__)
MAX_SPREADSHEET_ROWS = 50_000


@router.post("/parse")
def parse_test_data(excel_file: UploadFile = File(...)):
    """Sube un Excel con datos de prueba y extrae tarjetas, cuentas, cedulas."""
    if not excel_file.filename or not excel_file.filename.lower().endswith(".xlsx"):
        excel_file.file.close()
        raise HTTPException(status_code=400, detail="Debe subir un archivo .xlsx")

    try:
        from openpyxl import load_workbook

        with TemporaryDirectory(prefix="cms-runner-testdata-") as temporary_dir:
            destination = Path(temporary_dir) / Path(excel_file.filename).name
            copy_upload_to_path(excel_file, destination)
            validate_xlsx_archive(destination)
            workbook = load_workbook(destination, read_only=True, data_only=True)
            try:
                worksheet = workbook.active
                rows = iter(worksheet.iter_rows(values_only=True))
                first_row = next(rows, None)
                if first_row is None:
                    raise UploadValidationError("El Excel esta vacio")

                headers = [str(header).lower().strip() if header else "" for header in first_row]
                cards: set[str] = set()
                accounts: set[str] = set()
                clients: set[str] = set()
                preview: list[dict[str, str]] = []
                total_rows = 0

                for row_number, row in enumerate(rows, start=1):
                    if row_number > MAX_SPREADSHEET_ROWS:
                        raise UploadValidationError(
                            f"El Excel supera el limite de {MAX_SPREADSHEET_ROWS} filas",
                            status_code=413,
                        )
                    row_dict = _parse_test_data_row(row, headers, cards, accounts, clients)
                    if row_dict:
                        total_rows += 1
                        if len(preview) < 5:
                            preview.append(row_dict)
            finally:
                workbook.close()

        return {
            "filename": excel_file.filename,
            "columns": headers,
            "total_rows": total_rows,
            "cards": sorted(list(cards)),
            "accounts": sorted(list(accounts)),
            "clients": sorted(list(clients)),
            "preview": preview,
        }
    except UploadValidationError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from error
    except Exception as error:
        logger.exception("No se pudo procesar el Excel de datos de prueba")
        raise HTTPException(status_code=400, detail="No se pudo leer el Excel de datos de prueba") from error
    finally:
        excel_file.file.close()


def _parse_test_data_row(
    row: tuple[object, ...],
    headers: list[str],
    cards: set[str],
    accounts: set[str],
    clients: set[str],
) -> dict[str, str]:
    row_data: dict[str, str] = {}
    for index, header in enumerate(headers):
        if not header or index >= len(row) or row[index] is None:
            continue
        value = str(row[index]).strip()
        row_data[header] = value
        if header in ("card_number", "tarjeta", "numero_tarjeta", "nro_tarjeta"):
            if value.isdigit() and len(value) >= 14:
                cards.add(value)
        elif header in ("cuenta", "nro_cuenta", "numero_cuenta"):
            if value.isdigit():
                accounts.add(value)
        elif header in ("cliente", "identificacion", "cedula"):
            if value.isdigit():
                clients.add(value)
    return row_data
