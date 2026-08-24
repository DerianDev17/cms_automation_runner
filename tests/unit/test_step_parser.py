"""Tests unitarios para el StepParser."""

import pytest
from cms_automation.runner_app.step_parser import parse_description, parse_to_dict


def test_parse_empty():
    assert parse_description("") == []
    assert parse_description("   ") == []


def test_parse_fill_card():
    steps = parse_description("1. Ingresar tarjeta 4232160000000001", "CM14")
    assert len(steps) == 1
    assert steps[0].action == "fill"
    assert steps[0].value == "4232160000000001"


def test_parse_click_buscar():
    steps = parse_description("2. Hacer clic en Buscar", "CM14")
    assert len(steps) == 1
    assert steps[0].action == "click"
    assert steps[0].retry_on_blur is True


def test_parse_click_imprimir():
    steps = parse_description("3. Hacer clic en Imprimir", "CM14")
    assert len(steps) == 1
    assert steps[0].action == "click"
    assert steps[0].retry_on_blur is True


def test_parse_full_flow():
    desc = """1. Ingresar al modulo CM14
2. Ingresar tarjeta 4232160000000001
3. Hacer clic en Buscar
4. Hacer clic en Imprimir
5. Validar que se muestre la trazabilidad"""
    steps = parse_description(desc, "CM14")
    assert len(steps) == 5
    assert steps[0].action == "navigate"
    assert steps[1].action == "fill"
    assert steps[2].action == "click"
    assert steps[3].action == "click"
    assert steps[4].action == "assert"


def test_parse_select():
    steps = parse_description("Seleccionar la opcion Oficina Origen", "CM60")
    assert steps[0].action == "select"


def test_parse_wait():
    steps = parse_description("Esperar 5 segundos")
    assert steps[0].action == "wait"
    assert steps[0].value == "5000"


def test_parse_fill_cedula():
    steps = parse_description("Digitar cedula 1712345678", "CM01")
    assert steps[0].action == "fill"
    assert steps[0].value == "1712345678"


def test_parse_to_dict():
    desc = "1. Ingresar tarjeta 4232160000000001\n2. Hacer clic en Buscar"
    result = parse_to_dict(desc, "CM14")
    assert len(result) == 2
    assert result[0]["action"] == "fill"
    assert result[0]["value"] == "4232160000000001"
    assert result[1]["action"] == "click"
    assert result[1]["retry_on_blur"] is True


def test_parse_fill_credit_card_in_text():
    steps = parse_description("Poner en el campo el numero 4111111111111111", "CM14")
    assert steps[0].action == "fill"
    assert steps[0].value == "4111111111111111"


def test_parse_click_aceptar():
    steps = parse_description("Presionar Aceptar", "CM04")
    assert steps[0].action == "click"


def test_parse_validate_resultados():
    steps = parse_description("Validar que muestre resultados en la tabla", "CM60")
    assert steps[0].action == "assert"
    assert steps[0].selector is None


def test_parse_single_line():
    steps = parse_description("Hacer clic en Buscar")
    assert len(steps) == 1
    assert steps[0].action == "click"


@pytest.mark.parametrize(
    ("description", "module_code", "action", "target", "value"),
    [
        (
            "Ingresar al CMS y abrir el módulo CM35",
            "CM35",
            "navigate",
            None,
            "CM35",
        ),
        ("Hacer clic en 'Solicitar'", "CM02", "click", "Solicitar", None),
        ("Guardar los cambios", "CM06", "click", "Guardar", None),
        (
            "Ingresar la cantidad de tarjetas innominadas a solicitar",
            "CM70",
            "fill",
            "cantidad de tarjetas innominadas",
            None,
        ),
        (
            "Verificar que se muestre la pantalla Parámetros de Costos",
            "CM35",
            "assert",
            "Parámetros de Costos",
            None,
        ),
        (
            "Seleccionar un canal específico",
            "CM83",
            "select",
            "canal",
            None,
        ),
        (
            "Seleccionar la opción 'Detalles'",
            "WS01",
            "select",
            None,
            "Detalles",
        ),
        (
            "Capturar la vista final como evidencia",
            "CM35",
            "capture",
            None,
            None,
        ),
        (
            "Nota: el rango de vencimiento tiene prioridad",
            "CM18",
            "manual",
            None,
            None,
        ),
        (
            "Realizar las modificaciones según el caso",
            "CM06",
            "manual",
            None,
            None,
        ),
    ],
)
def test_parse_semantic_targets_for_different_case_families(
    description,
    module_code,
    action,
    target,
    value,
):
    step = parse_description(description, module_code)[0]

    assert step.action == action
    assert step.target == target
    assert step.value == value


def test_parse_navigation_supports_every_implemented_module():
    from cms_automation.runner_app.module_catalog import MODULE_CATALOG

    implemented_modules = [module for module in MODULE_CATALOG if module.test_path]

    for module in implemented_modules:
        step = parse_description(f"Abrir el módulo {module.code}", module.code)[0]
        assert step.action == "navigate", module.code
        assert step.value == module.code
        assert step.frame_name == f"iframe_{module.code}"


def test_unrecognized_instruction_is_manual_instead_of_guessing_a_click():
    step = parse_description("Coordinar la aprobación externa", "CM10")[0]

    assert step.action == "manual"
    assert step.selector is None
    assert step.target is None
