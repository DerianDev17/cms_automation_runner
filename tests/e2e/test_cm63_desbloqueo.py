"""
Prueba end‑to‑end del módulo CM63 – Desbloqueo de Tarjetas.
Ejecuta el desbloqueo de una tarjeta y valida que se complete exitosamente.
"""

import pytest
from pages.cm63_desbloqueo_page import CM63DesbloqueoPage


@pytest.mark.cm63
def test_cm63_desbloqueo(page, login):
    """
    Prueba CM63: abre el módulo de Desbloqueo desde el menú,
    ejecuta una consulta individual y valida el resultado exitoso.
    """
    menu = login("admin")
    po = CM63DesbloqueoPage(page)
    po.open_from_menu(menu)
    result = po.run_single()
    assert result["success"]
