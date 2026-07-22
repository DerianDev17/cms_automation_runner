"""
Prueba end-to-end del modulo CM89 - Tarjetas por Vencer.
Genera el reporte de tarjetas proximas a vencer y valida resultados.
"""

import pytest

from cms_automation.pages.cm89_vencer_page import CM89VencerPage


@pytest.mark.cm89
def test_cm89_vencer(page, login):
    menu = login("admin")
    cm89 = CM89VencerPage(page)
    cm89.open_from_menu(menu)
    cm89.set_filters()
    result = cm89.generate_and_capture()
    assert result["success"]
    cm89.validar_resultados()
