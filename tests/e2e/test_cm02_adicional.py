"""
Prueba end-to-end del módulo CM02 – Solicitud de Tarjeta Adicional.
"""
import pytest
from pages.cm02_adicional_page import CM02AdicionalPage


@pytest.mark.cm02
def test_cm02_run(page, login):
    menu = login("admin")
    po = CM02AdicionalPage(page)
    po.open_from_menu(menu)
    result = po.run_single()
    assert result["success"]
