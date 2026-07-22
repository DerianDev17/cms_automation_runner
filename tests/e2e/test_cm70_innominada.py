"""
Prueba end-to-end del módulo CM70 – Solicitud de Tarjeta Innominada.
"""
import pytest
from pages.cm70_solicitud_innominada_page import CM70SolicitudInnominadaPage
from cms_automation.utils.e2e_helpers import require_success, skip_if_data_unavailable


@pytest.mark.cm70
def test_cm70_run(page, login):
    menu = login("admin")
    po = CM70SolicitudInnominadaPage(page)
    po.open_from_menu(menu)
    try:
        result = po.run_single()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    require_success(result, "CM70")
    print(f"\nCM70 solicitud: cantidad={result.get('cantidad')} reporte={result.get('report_screenshot')}")
