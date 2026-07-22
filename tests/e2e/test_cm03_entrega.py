"""
Prueba end-to-end del módulo CM03 – Entrega de Tarjetas.
"""
import pytest
from pages.cm03_entrega_page import CM03EntregaPage
from cms_automation.utils.e2e_helpers import require_success, skip_if_data_unavailable


@pytest.mark.cm03
def test_cm03_run(page, login):
    menu = login("admin")
    po = CM03EntregaPage(page)
    po.open_from_menu(menu)
    try:
        result = po.run_single()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    require_success(result, "CM03")
    print(f"\nCM03 entrega: tarjeta={result.get('card_number')} evidencia={result.get('final_screenshot')}")
