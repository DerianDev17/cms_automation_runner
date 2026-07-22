"""
Prueba end‑to‑end del módulo CM04 – Suspensión de Tarjetas.
Ejecuta la suspensión de una tarjeta y valida que se complete exitosamente.
"""

import pytest
from pages.cm04_suspension_page import CM04SuspensionPage
from cms_automation.utils.e2e_helpers import require_success, skip_if_data_unavailable


@pytest.mark.cm04
def test_cm04_suspension(page, login):
    """
    Prueba CM04: abre el módulo de Suspensión desde el menú,
    ejecuta una consulta individual y valida el resultado exitoso.
    """
    menu = login("admin")
    po = CM04SuspensionPage(page)
    po.open_from_menu(menu)
    try:
        result = po.run_single()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    require_success(result, "CM04")
    print(f"\nCM04 suspension: tarjeta={result.get('card_number')} reporte={result.get('report_screenshot')}")
