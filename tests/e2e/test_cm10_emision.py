"""
Prueba end-to-end del módulo CM10 – Emisión de Tarjetas.
"""
import pytest
from pages.cm10_emision_page import CM10EmisionPage
from cms_automation.utils.e2e_helpers import require_success, skip_if_data_unavailable


@pytest.mark.cm10
def test_cm10_run(page, login):
    menu = login("admin")
    po = CM10EmisionPage(page)
    po.open_from_menu(menu)
    try:
        result = po.run_single()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    require_success(result, "CM10")
    print(f"\nCM10 emision: fecha={result.get('fecha_emision')} reporte={result.get('report_screenshot')}")
