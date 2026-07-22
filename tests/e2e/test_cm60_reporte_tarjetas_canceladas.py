"""
Prueba end‑to‑end del módulo CM60 – Reporte de Tarjetas Canceladas.
Busca tarjetas canceladas en un rango de fechas y valida resultados.
"""

import pytest

from cms_automation.pages.cm60_canceladas_page import CM60CanceladasPage
from cms_automation.utils.test_data import DataUnavailable, mark_data_unavailable
from datetime import date, timedelta


@pytest.mark.cm60
def test_cm60_reporte_tarjetas_canceladas(page, login):
    menu = login()
    cm60 = CM60CanceladasPage(page)
    cm60.open_from_menu(menu)
    cm60.set_date_range_days(15)
    try:
        cm60.set_filters(por="Oficina Origen", oficina="Todas", motivo="Todos")
    except DataUnavailable as exc:
        mark_data_unavailable(str(exc))
    cm60.generate_and_capture(screenshot_report="screenshot_cm60_report.png", screenshot_result="screenshot_cm60_result.png")