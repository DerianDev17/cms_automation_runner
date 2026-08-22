"""Lectura del guion Excel del CMS."""

from __future__ import annotations

import re
from pathlib import Path

from openpyxl import load_workbook

from .models import ExcelCase


CASE_PREFIX = "CP-ENTIDAD-CMS-"
MODULE_PATTERN = re.compile(r"\b(?:CM[A-Z0-9]{2}|WS\d{2}|MD\d{2})\b", re.IGNORECASE)


def _cell(row: tuple[object, ...], index: int) -> str:
    if index >= len(row) or row[index] is None:
        return ""
    return str(row[index]).strip()


def detect_module(case_name: str) -> str:
    """Extrae el codigo de modulo desde el nombre del caso."""
    match = MODULE_PATTERN.search(case_name or "")
    return match.group(0).upper() if match else ""


def load_excel_cases(path: str | Path, sheet_name: str = "CMS") -> list[ExcelCase]:
    """Carga los casos CP-ENTIDAD-CMS-* desde la hoja CMS."""
    workbook_path = Path(path)
    if not workbook_path.exists():
        raise FileNotFoundError(f"No existe el archivo Excel: {workbook_path}")

    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        if sheet_name not in workbook.sheetnames:
            raise ValueError(f"El Excel no contiene la hoja requerida: {sheet_name}")

        worksheet = workbook[sheet_name]
        cases: list[ExcelCase] = []
        for row_number, row in enumerate(worksheet.iter_rows(values_only=True), start=1):
            identifier = _cell(row, 1)
            if not identifier.startswith(CASE_PREFIX):
                continue

            name = _cell(row, 5)
            cases.append(
                ExcelCase(
                    identifier=identifier,
                    module=detect_module(name),
                    name=name,
                    description=_cell(row, 6),
                    expected_result=_cell(row, 7),
                    source_status=_cell(row, 10),
                    row_number=row_number,
                )
            )
    finally:
        workbook.close()

    if not cases:
        raise ValueError("No se encontraron casos CP-ENTIDAD-CMS-* en la hoja CMS")
    return cases
