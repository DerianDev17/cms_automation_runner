"""
Prueba end-to-end del módulo CM83 – Cupos por Oficina.
"""
import pytest
from pages.cm83_cupos_oficina_page import CM83CuposOficinaPage
from cms_automation.utils.e2e_helpers import skip_if_data_unavailable


@pytest.mark.cm83
def test_cm83_run(page, login):
    menu = login("admin")
    po = CM83CuposOficinaPage(page)
    po.open_from_menu(menu)
    try:
        result = po.run_single()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    assert result["success"]
