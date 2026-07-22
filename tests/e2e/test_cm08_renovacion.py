"""
Prueba end‑to‑end del módulo CM08 – Renovación de Tarjetas.
Ejecuta la renovación de una tarjeta y valida que se complete exitosamente.
"""

import pytest
from pages.cm08_renovacion_page import CM08RenovacionPage


@pytest.mark.cm08
def test_cm08_renovacion(page, login):
    """
    Prueba CM08: abre el módulo de Renovación desde el menú,
    ejecuta una consulta individual y valida el resultado exitoso.
    """
    menu = login("admin")
    po = CM08RenovacionPage(page)
    po.open_from_menu(menu)
    result = po.run_single()
    assert result["success"]
