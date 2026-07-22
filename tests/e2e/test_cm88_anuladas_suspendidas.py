"""
Prueba end-to-end del modulo CM88 - Anuladas y Suspendidas.
Genera el reporte de tarjetas anuladas/suspendidas y valida resultados.
"""

import pytest

from cms_automation.pages.cm88_anuladas_suspendidas_page import CM88AnuladasSuspendidasPage


@pytest.mark.cm88
def test_cm88_anuladas_suspendidas(page, login):
    menu = login("admin")
    cm88 = CM88AnuladasSuspendidasPage(page)
    cm88.open_from_menu(menu)
    cm88.set_filters()
    result = cm88.generate_and_capture()
    assert result["success"]
    cm88.validar_resultados()
