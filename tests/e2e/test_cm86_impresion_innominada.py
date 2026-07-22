"""
Prueba end-to-end del módulo CM86 – Impresión de Tarjeta Innominada.
"""
import pytest
from pages.cm86_impresion_innominada_page import CM86ImpresionInnominadaPage


@pytest.mark.cm86
def test_cm86_run(page, login):
    menu = login("admin")
    po = CM86ImpresionInnominadaPage(page)
    po.open_from_menu(menu)
    result = po.run_single()
    assert result["success"]
