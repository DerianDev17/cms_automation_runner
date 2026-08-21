"""Prueba end-to-end de CM35 - Parametros de Costos."""

from pathlib import Path

import pytest

from pages.cm35_parametros_costos_page import CM35ParametrosCostosPage


@pytest.mark.cm35
def test_cm35_parametros_costos(page, login):
    menu = login("admin")
    cm35 = CM35ParametrosCostosPage(page)
    cm35.open_from_menu(menu)

    configuration = cm35.inspect_configuration()
    evidence_path = cm35.capture_final_state()

    assert configuration["parameter_count"] > 0
    assert configuration["selected_parameter_count"] > 0
    assert configuration["editable_value_count"] > 0
    assert Path(evidence_path).is_file()
