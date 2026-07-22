"""
Prueba end-to-end del módulo CM83 – Cupos por Oficina.
"""
import pytest
from pages.cm83_cupos_oficina_page import CM83CuposOficinaPage


@pytest.mark.cm83
def test_cm83_run(page, login):
    menu = login("admin")
    po = CM83CuposOficinaPage(page)
    po.open_from_menu(menu)
    result = po.run_single()
    assert result["success"]
