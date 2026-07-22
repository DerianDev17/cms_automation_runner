"""
Prueba end‑to‑end del módulo CM11 – Cambio de Clave de Tarjetas.
Ejecuta el cambio de clave de una tarjeta y valida que se complete exitosamente.
"""

import pytest
from pages.cm11_cambio_clave_page import CM11CambioClavePage


@pytest.mark.cm11
def test_cm11_cambio_clave(page, login):
    """
    Prueba CM11: abre el módulo de Cambio de Clave desde el menú,
    ejecuta una consulta individual y valida el resultado exitoso.
    """
    menu = login("admin")
    po = CM11CambioClavePage(page)
    po.open_from_menu(menu)
    result = po.run_single()
    assert result["success"]
