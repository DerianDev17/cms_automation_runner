"""
Prueba end‑to‑end del módulo CM16 – Tarjetas por Cuentas.
Consulta las tarjetas asociadas a una cuenta bancaria y valida resultados.
"""

import pytest

from cms_automation.pages.cm16_cuenta_page import CM16CuentaPage
from cms_automation.utils.test_data import mark_data_unavailable
from cms_automation.utils.e2e_helpers import require_any_success, skip_if_data_unavailable


@pytest.mark.cm16
def test_cm16_tarjetas_por_cuentas(page, login):
    """
    Prueba CM16: genera el reporte 'Tarjetas por Cuenta' para todas las cuentas del CSV.
    Valida que al menos una cuenta sea procesada exitosamente.
    """
    menu = login()
    cm16 = CM16CuentaPage(page)
    cm16.open_from_menu(menu)

    # Ejecutar prueba con manejo de resultados
    try:
        results = cm16.run_all_from_csv()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    
    # Validar que al menos una cuenta fue procesada exitosamente
    if results['total_accounts'] == 0:
        mark_data_unavailable("No se encontraron cuentas para procesar en CM16")
    require_any_success(results, "CM16", "cuenta")
    
    # Imprimir resumen de resultados
    print(f"\nResumen CM16:")
    print(f"- Total de cuentas: {results['total_accounts']}")
    print(f"- Exitosas: {len(results['successful'])}")
    print(f"- Fallidas: {len(results['failed'])}")
    
    if results['failed']:
        print("\nCuentas fallidas:")
        for failure in results['failed']:
            print(f"  - {failure['cuenta']} ({failure['tipo']}): {failure['error']}")
    
    # La prueba pasa si al menos una cuenta fue exitosa
    assert len(results['successful']) > 0, "La prueba falló: ninguna cuenta fue procesada exitosamente"
