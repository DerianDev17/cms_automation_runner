"""
Prueba end‑to‑end del módulo CM44 – Reimpresión de Documentos de Solicitud.
Busca una solicitud y descarga el reporte de reimpresión.
"""

import pytest
from cms_automation.pages.cm44_reimpresion_page import CM44ReimpresionPage
from cms_automation.utils.e2e_helpers import require_any_success, skip_if_data_unavailable


CARD_NUMBER = "4281502050002267"


@pytest.mark.cm44
def test_cm44_reimpresion_documentos(page, login):
    menu = login()
    cm44 = CM44ReimpresionPage(page)
    cm44.open_from_menu(menu)
    # delegar ejecución al page-object (usa CSV por defecto)
    try:
        results = cm44.run_all_from_csv()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    require_any_success(results, "CM44", "card_number")
    print(f"\nCM44 reimpresion: exitosas={len(results['successful'])}")
