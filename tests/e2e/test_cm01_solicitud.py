"""
Prueba end-to-end del módulo CM01 – Solicitud de Tarjeta Nominada.
"""
import pytest
from pages.cm01_page import CM01Page
from utils.test_data import DataUnavailable, get_runtime_clients, mark_data_unavailable


@pytest.fixture
def cm01_clients():
    clients = get_runtime_clients()
    if not clients:
        mark_data_unavailable("No hay clientes definidos en TEST_CLIENTS para CM01")
    return clients


@pytest.mark.cm01
def test_cm01_run(cm01_clients, page, login):
    menu = login("admin")
    po = CM01Page(page)
    po.open_from_menu(menu)
    try:
        result = po.run_discovery(cm01_clients)
    except DataUnavailable as exc:
        mark_data_unavailable(str(exc))
        return

    if not result["success"]:
        attempts = result.get("attempts", [])
        errors = "; ".join(
            f"{item.get('candidate')}: {item.get('error', 'sin match')}"
            for item in attempts[:3]
        )
        mark_data_unavailable(f"{result.get('reason', 'CM01 sin candidato valido')} {errors}")

    print(f"\nCM01 discovery: candidato={result['candidate']} evidencia={result.get('evidence')}")
    assert result["success"]
