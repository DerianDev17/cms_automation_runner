"""Catalogo que conecta casos del Excel con tests pytest existentes."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

from .models import ExcelCase, ExecutionTarget


PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class ModuleTestCase:
    case_id: str
    name: str
    line_number: int


IMPLEMENTED_MODULES: dict[str, tuple[str, str]] = {
    "CM01": ("tests/e2e/test_cm01_solicitud.py", "cm01"),
    "CM02": ("tests/e2e/test_cm02_adicional.py", "cm02"),
    "CM03": ("tests/e2e/test_cm03_entrega.py", "cm03"),
    "CM04": ("tests/e2e/test_cm04_suspension.py", "cm04"),
    "CM06": ("tests/e2e/test_cm06_mantenimiento.py", "cm06"),
    "CM07": ("tests/e2e/test_cm07_recepcion.py", "cm07"),
    "CM08": ("tests/e2e/test_cm08_renovacion.py", "cm08"),
    "CM10": ("tests/e2e/test_cm10_emision.py", "cm10"),
    "CM11": ("tests/e2e/test_cm11_cambio_clave.py", "cm11"),
    "CM13": ("tests/e2e/test_cm13_activacion.py", "cm13"),
    "CM14": ("tests/e2e/test_cm14_trazabilidad_tarjetas.py", "cm14"),
    "CM16": ("tests/e2e/test_cm16_tarjetas_por_cuentas.py", "cm16"),
    "CM17": ("tests/e2e/test_cm17_costos.py", "cm17"),
    "CM18": ("tests/e2e/test_cm18_reporte_tarjetas_por_opcion.py", "cm18"),
    "CM19": ("tests/e2e/test_cm19_historial_tarjetas_debito.py", "cm19"),
    "CM21": ("tests/e2e/test_cm21_reporte_consultas_clave.py", "cm21"),
    "CM22": ("tests/e2e/test_cm22_reporte_tarjetas_por_procesos.py", "cm22"),
    "CM44": ("tests/e2e/test_cm44_reimpresion_documentos.py", "cm44"),
    "CM45": ("tests/e2e/test_cm45_personal.py", "cm45"),
    "CM46": ("tests/e2e/test_cm46_reporte_lotes_pendientes.py", "cm46"),
    "CM60": ("tests/e2e/test_cm60_reporte_tarjetas_canceladas.py", "cm60"),
    "CM63": ("tests/e2e/test_cm63_desbloqueo.py", "cm63"),
    "CM70": ("tests/e2e/test_cm70_innominada.py", "cm70"),
    "CM83": ("tests/e2e/test_cm83_cupos_oficina.py", "cm83"),
    "CM85": ("tests/e2e/test_cm85_reporte_tarjetas_emitidas.py", "cm85"),
    "CM86": ("tests/e2e/test_cm86_impresion_innominada.py", "cm86"),
    "CM87": ("tests/e2e/test_cm87_historia_oficina.py", "cm87"),
    "CM88": ("tests/e2e/test_cm88_anuladas_suspendidas.py", "cm88"),
    "CM89": ("tests/e2e/test_cm89_vencer.py", "cm89"),
    "CM97": ("tests/e2e/test_cm97_bin.py", "cm97"),
    "CMA4": ("tests/e2e/test_cma4_emitidas_producto.py", "cma4"),
    "CMB7": ("tests/e2e/test_cmb7_adicional_innominada.py", "cmb7"),
    "CMC2": ("tests/e2e/test_cmc2_reposicion.py", "cmc2"),
    "MD16": ("tests/e2e/test_md16_autorizaciones.py", "md16"),
    "WS01": ("tests/e2e/test_ws01_movimientos_switch.py", "ws01"),
    "WS02": ("tests/e2e/test_ws02_consulta_transacciones_switch.py", "ws02"),
}


def target_for_module(module: str) -> ExecutionTarget:
    module_code = (module or "").upper()
    if module_code in IMPLEMENTED_MODULES:
        test_path, marker = IMPLEMENTED_MODULES[module_code]
        return ExecutionTarget(module_code, test_path, marker, True)
    return ExecutionTarget(
        module_code or "SIN_MODULO",
        None,
        None,
        False,
        "N/A - no automatizado",
    )


def test_cases_for_module(module: str) -> list[ModuleTestCase]:
    """Descubre casos pytest declarados sin importar ni ejecutar el archivo."""
    target = target_for_module(module)
    if not target.implemented or not target.test_path:
        return []

    test_file = PROJECT_ROOT / target.test_path
    if not test_file.is_file():
        return []

    tree = ast.parse(test_file.read_text(encoding="utf-8"), filename=str(test_file))
    cases: list[ModuleTestCase] = []

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("test_"):
                cases.append(ModuleTestCase(node.name, node.name, node.lineno))
            continue

        if isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            for child in node.body:
                if (
                    isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and child.name.startswith("test_")
                ):
                    case_id = f"{node.name}::{child.name}"
                    cases.append(ModuleTestCase(case_id, child.name, child.lineno))

    return cases


def build_execution_plan(cases: list[ExcelCase]) -> list[tuple[ExcelCase, ExecutionTarget]]:
    return [(case, target_for_module(case.module)) for case in cases]
