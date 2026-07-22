"""
Prueba end-to-end del módulo CMB7 – Adicional de Tarjeta Innominada.
"""
import pytest
from pages.cmb7_adicional_innominada_page import CMB7AdicionalInnominadaPage


@pytest.mark.cmb7
def test_cmb7_run(page, login):
    menu = login("admin")
    po = CMB7AdicionalInnominadaPage(page)
    po.open_from_menu(menu)
    result = po.run_single()
    assert result["success"]
