"""
Prueba end‑to‑end del módulo CMC2 – Reposición de Tarjetas Anuladas.
Ejecuta la reposición de una tarjeta anulada y valida que se complete exitosamente.
"""

import pytest
from pages.cmc2_reposicion_anuladas_page import CMC2ReposicionAnuladasPage


@pytest.mark.cmc2
def test_cmc2_reposicion(page, login):
    """
    Prueba CMC2: abre el módulo de Reposición de Anuladas desde el menú,
    ejecuta una consulta individual y valida el resultado exitoso.
    """
    menu = login("admin")
    po = CMC2ReposicionAnuladasPage(page)
    po.open_from_menu(menu)
    result = po.run_single()
    assert result["success"]
