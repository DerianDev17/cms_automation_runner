from pages.cm22_procesos_page import CM22ProcesosPage
from pages.cm46_lotes_pendientes_page import CM46LotesPendientesPage


def test_cm22_recognizes_the_authorized_empty_result():
    assert CM22ProcesosPage._is_empty_result(
        "Central: No existen movimientos registrados"
    )
    assert not CM22ProcesosPage._is_empty_result("Error inesperado")


def test_cm46_recognizes_the_authorized_empty_result_case_insensitively():
    assert CM46LotesPendientesPage._is_empty_result(
        "No existen tarjetas Pendientes."
    )
    assert not CM46LotesPendientesPage._is_empty_result("Reporte generado")
