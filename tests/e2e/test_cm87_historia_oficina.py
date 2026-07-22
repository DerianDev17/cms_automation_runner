"""
Prueba end-to-end del modulo CM87 - Historia de Oficina.
Genera el reporte historico de oficina y valida resultados.
"""

import pytest

from cms_automation.pages.cm87_historia_oficina_page import CM87HistoriaOficinaPage


@pytest.mark.cm87
def test_cm87_historia_oficina(page, login):
    menu = login("admin")
    cm87 = CM87HistoriaOficinaPage(page)
    cm87.open_from_menu(menu)
    result = cm87.generate_and_capture()
    assert result["success"]
    cm87.validar_resultados()
