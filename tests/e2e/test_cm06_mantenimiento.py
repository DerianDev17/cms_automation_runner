"""
Prueba end‑to‑end del módulo CM06 – Mantenimiento de Tarjetas.
Ejecuta el mantenimiento de una tarjeta y valida que se complete exitosamente.
"""

import pytest

from cms_automation.pages.cm06_mantenimiento_page import CM06MantenimientoPage
from cms_automation.utils.e2e_helpers import require_success, skip_if_data_unavailable


@pytest.mark.cm06
def test_cm06_mantenimiento(page, login):
    """
    Prueba CM06: abre el módulo de Mantenimiento desde el menú,
    ejecuta una consulta individual y valida el resultado exitoso.
    """
    menu = login("admin")
    po = CM06MantenimientoPage(page)
    po.open_from_menu(menu)
    try:
        result = po.run_single()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    require_success(result, "CM06")
