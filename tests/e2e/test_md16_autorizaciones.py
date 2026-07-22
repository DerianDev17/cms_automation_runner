"""
Prueba end-to-end del modulo MD16 - Autorizaciones.
Consulta las autorizaciones y valida resultados.
"""

import pytest

from cms_automation.pages.md16_autorizaciones_page import MD16AutorizacionesPage


@pytest.mark.md16
def test_md16_autorizaciones(page, login):
    menu = login("admin")
    md16 = MD16AutorizacionesPage(page)
    md16.open_from_menu(menu)
    md16.set_filters()
    result = md16.consultar_y_capturar()
    assert result["success"]
    md16.validar_resultados()
