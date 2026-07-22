"""
Prueba end‑to‑end del módulo CM06 – Mantenimiento de Tarjetas.
Ejecuta el mantenimiento de una tarjeta y valida que se complete exitosamente.
"""

import pytest
from pages.cm06_mantenimiento_page import CM06MantenimientoPage


@pytest.mark.cm06
def test_cm06_mantenimiento(page, login):
    """
    Prueba CM06: abre el módulo de Mantenimiento desde el menú,
    ejecuta una consulta individual y valida el resultado exitoso.
    """
    menu = login("admin")
    po = CM06MantenimientoPage(page)
    po.open_from_menu(menu)
    result = po.run_single()
    assert result["success"]
