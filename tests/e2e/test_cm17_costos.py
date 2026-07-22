"""
Prueba end-to-end del modulo CM17 - Costos.
Genera el reporte de costos y valida resultados.
"""

import pytest

from cms_automation.pages.cm17_costos_page import CM17CostosPage


@pytest.mark.cm17
def test_cm17_costos(page, login):
    menu = login("admin")
    cm17 = CM17CostosPage(page)
    cm17.open_from_menu(menu)
    cm17.set_filters()
    result = cm17.generate_and_capture()
    assert result["success"]
    cm17.validar_resultados()
