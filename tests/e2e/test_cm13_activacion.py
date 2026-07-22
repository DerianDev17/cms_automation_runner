"""
Prueba end‑to‑end del módulo CM13 – Activación de Tarjetas.
Ejecuta la activación de una tarjeta y valida que se complete exitosamente.
"""

import pytest
from pages.cm13_activacion_page import CM13ActivacionPage


@pytest.mark.cm13
def test_cm13_activacion(page, login):
    """
    Prueba CM13: abre el módulo de Activación desde el menú,
    ejecuta una consulta individual y valida el resultado exitoso.
    """
    menu = login("admin")
    po = CM13ActivacionPage(page)
    po.open_from_menu(menu)
    result = po.run_single()
    assert result["success"]
