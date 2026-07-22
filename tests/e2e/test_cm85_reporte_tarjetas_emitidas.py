"""
Prueba end‑to‑end del módulo CM85 – Reporte de Tarjetas Emitidas.
Genera y exporta el reporte en un rango de fechas.
"""

import pytest

from cms_automation.pages.cm85_emitidas_page import CM85EmitidasPage
from cms_automation.utils.test_data import DataUnavailable, load_cases, mark_data_unavailable


@pytest.fixture
def cm85_case():
    try:
        return load_cases("cm85", required_columns={"bin", "modelo", "fecha_emision"})[0]
    except DataUnavailable as exc:
        mark_data_unavailable(str(exc))


@pytest.mark.cm85
def test_cm85_reporte_tarjetas_emitidas(cm85_case, page, login):
    menu = login()
    cm85 = CM85EmitidasPage(page)
    cm85.open_from_menu(menu)

    try:
        cm85.set_bin(cm85_case["bin"])
    except DataUnavailable as exc:
        mark_data_unavailable(str(exc))
    cm85.uncheck_modelo_oficina()
    try:
        cm85.set_modelo(cm85_case["modelo"])
    except DataUnavailable as exc:
        mark_data_unavailable(str(exc))
    cm85.set_fecha_emision(cm85_case["fecha_emision"])

    cm85.procesar_and_capture(screenshot_report="screenshot_cm85_report.png")
