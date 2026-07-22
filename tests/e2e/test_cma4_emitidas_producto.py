"""
Prueba end-to-end del modulo CMA4 - Emitidas por Producto.
Genera el reporte de tarjetas emitidas por producto y valida resultados.
"""

import pytest

from cms_automation.pages.cma4_emitidas_producto_page import CMA4EmitidasProductoPage


@pytest.mark.cma4
def test_cma4_emitidas_producto(page, login):
    menu = login("admin")
    cma4 = CMA4EmitidasProductoPage(page)
    cma4.open_from_menu(menu)
    cma4.set_filters(producto="Todos")
    result = cma4.generate_and_capture()
    assert result["success"]
    cma4.validar_resultados()
