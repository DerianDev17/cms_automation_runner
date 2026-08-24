"""
Prueba end‑to‑end del módulo CM19 – Historial de Tarjetas de Débito.
Consulta el historial de una tarjeta de débito determinada.
"""

import pytest
from cms_automation.pages.cm19_historial_page import CM19HistorialPage
from cms_automation.utils.e2e_helpers import skip_if_data_unavailable


@pytest.mark.cm19
def test_cm19_historial_tarjetas_debito(page, login):
    menu = login()
    cm19 = CM19HistorialPage(page)
    cm19.open_from_menu(menu)
    # delegar la ejecución completa (carga de CSV y flujo por tarjeta)
    try:
        cm19.run_all_from_csv()
    except Exception as exc:
        skip_if_data_unavailable(exc)
