"""
Prueba end‑to‑end del módulo CM18 – Reporte de Tarjetas por Opción.
Selecciona una opción y genera el reporte.
"""

import pytest

from cms_automation.pages.cm18_opcion_page import CM18OpcionPage
from cms_automation.utils.e2e_helpers import require_success, skip_if_data_unavailable


@pytest.mark.cm18
def test_cm18_reporte_tarjetas_por_opcion(page, login):
    menu = login()
    cm18 = CM18OpcionPage(page)
    cm18.open_from_menu(menu)
    try:
        cm18.seleccionar_opcion("Opcion 1")
        result = cm18.generar_reporte()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    require_success(result, "CM18")
    print(f"\nCM18 reporte: evidencia={result.get('report_screenshot')}")
