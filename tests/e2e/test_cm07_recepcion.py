"""
Prueba end-to-end del módulo CM07 – Recepción de Tarjetas.
"""
import pytest
from pages.cm07_recepcion_page import CM07RecepcionPage
from cms_automation.utils.e2e_helpers import require_success, skip_if_data_unavailable


@pytest.mark.cm07
def test_cm07_run(page, login):
    menu = login("admin")
    po = CM07RecepcionPage(page)
    po.open_from_menu(menu)
    try:
        result = po.run_single()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    require_success(result, "CM07")
    print(f"\nCM07 recepcion: lote={result.get('lote')} reporte={result.get('report_screenshot')}")
