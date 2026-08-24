import pytest

from pages.cm35_parametros_costos_page import (
    CM35ParametrosCostosPage,
    _normalize_ui_text,
)
from utils.exceptions import ElementNotFoundError


class _FakeLocator:
    def __init__(self, *, text="", values=None):
        self.text = text
        self.values = values or []

    def inner_text(self):
        return self.text

    def evaluate_all(self, _script):
        return self.values


class _FakeFrame:
    def __init__(self, body_text, parameters=None, values=None):
        self.body_text = body_text
        self.parameters = parameters or []
        self.values = values or []

    def locator(self, selector):
        if selector == "body":
            return _FakeLocator(text=self.body_text)
        if selector == CM35ParametrosCostosPage.PARAMETER_SELECTS:
            return _FakeLocator(values=self.parameters)
        return _FakeLocator(values=self.values)


def test_cm35_text_normalization_handles_accents_and_whitespace():
    assert _normalize_ui_text("  CM35. Parámetros\n de   Costos ") == (
        "cm35. parametros de costos"
    )


def test_cm35_inspection_reports_selected_parameters_and_value_permissions():
    frame = _FakeFrame(
        "CM35 Parámetros de Costos",
        parameters=[
            {
                "key": "entidad",
                "selected_text": "CB COOPERATIVA",
                "selected_value": "205",
                "option_count": 1,
                "enabled": True,
            }
        ],
        values=[
            {"key": "costo-emision", "value": "2.50", "editable": True},
            {"key": "costo-aprobacion", "value": "1.25", "editable": False},
        ],
    )
    page_object = CM35ParametrosCostosPage(None)
    page_object._get_frame = lambda: frame

    result = page_object.inspect_configuration()

    assert result["parameter_count"] == 1
    assert result["selected_parameter_count"] == 1
    assert result["value_control_count"] == 2
    assert result["editable_value_count"] == 1
    assert result["read_only_value_count"] == 1
    assert result["editable_values"] == [
        {"key": "costo-emision", "value": "2.50", "editable": True}
    ]


def test_cm35_inspection_accepts_a_read_only_role():
    frame = _FakeFrame(
        "CM35 Parametros de Costos",
        parameters=[
            {
                "key": "entidad",
                "selected_text": "CB COOPERATIVA",
                "selected_value": "205",
                "option_count": 1,
                "enabled": False,
            }
        ],
        values=[{"key": "costo-emision", "value": "2.50", "editable": False}],
    )
    page_object = CM35ParametrosCostosPage(None)
    page_object._get_frame = lambda: frame

    result = page_object.inspect_configuration()

    assert result["value_control_count"] == 1
    assert result["editable_value_count"] == 0
    assert result["read_only_value_count"] == 1


def test_cm35_inspection_rejects_an_unexpected_screen():
    page_object = CM35ParametrosCostosPage(None)
    page_object._get_frame = lambda: _FakeFrame("Pantalla de otro modulo")

    with pytest.raises(ElementNotFoundError, match="pantalla esperada"):
        page_object.inspect_configuration()
