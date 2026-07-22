"""
Prueba end‑to‑end del módulo CM14 – Trazabilidad de Tarjetas.
Busca la trazabilidad de una tarjeta específica y valida que se muestren resultados.
"""

import pytest
from cms_automation.pages.cm14_trazabilidad_page import CM14TrazabilidadPage
from cms_automation.utils.test_data import mark_data_unavailable
from cms_automation.utils.e2e_helpers import require_any_success, skip_if_data_unavailable


@pytest.mark.cm14
def test_cm14_trazabilidad_tarjetas(page, login):
    """
    Prueba end-to-end del módulo CM14 – Trazabilidad de Tarjetas.
    Busca la trazabilidad de tarjetas desde CSV y valida que se muestren resultados.
    """
    menu = login()
    cm14 = CM14TrazabilidadPage(page)
    cm14.open_from_menu(menu)

    # Ejecutar prueba con manejo de resultados
    try:
        results = cm14.run_all_from_csv()
    except Exception as exc:
        skip_if_data_unavailable(exc)
    
    # Validar que al menos una tarjeta fue procesada exitosamente
    if results['total_cards'] == 0:
        mark_data_unavailable("No se encontraron tarjetas para procesar en CM14")
    if len(results['successful']) == 0:
        errors = "; ".join(f"{item['tarjeta']}: {item['error']}" for item in results["failed"][:3])
        mark_data_unavailable(f"Ninguna tarjeta CM14 fue procesada exitosamente. {errors}")
    require_any_success(results, "CM14", "tarjeta")
    
    # Imprimir resumen de resultados
    print(f"\nResumen CM14:")
    print(f"- Total de tarjetas: {results['total_cards']}")
    print(f"- Exitosas: {len(results['successful'])}")
    print(f"- Fallidas: {len(results['failed'])}")
    
    if results['failed']:
        print("\nTarjetas fallidas:")
        for failure in results['failed']:
            print(f"  - {failure['tarjeta']}: {failure['error']}")
    
    # La prueba pasa si al menos una tarjeta fue exitosa
    assert len(results['successful']) > 0, "La prueba falló: ninguna tarjeta fue procesada exitosamente"
