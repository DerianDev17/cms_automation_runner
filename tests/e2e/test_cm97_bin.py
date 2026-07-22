"""
Prueba end-to-end del modulo CM97 - Consulta por BIN.
Genera el reporte de tarjetas por BIN y valida resultados.
"""

import pytest

from cms_automation.pages.cm97_bin_page import CM97BinPage


@pytest.mark.cm97
def test_cm97_bin(page, login):
    menu = login("admin")
    cm97 = CM97BinPage(page)
    cm97.open_from_menu(menu)
    cm97.set_filters(bin_label="423216")
    result = cm97.generate_and_capture()
    assert result["success"]
    cm97.validar_resultados()
