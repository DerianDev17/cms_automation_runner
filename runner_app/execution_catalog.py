"""Catalogo que conecta casos del Excel con tests pytest existentes."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

from .module_catalog import implemented_module_tests
from .models import ExcelCase, ExecutionTarget


PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class ModuleTestCase:
    case_id: str
    name: str
    line_number: int


IMPLEMENTED_MODULES: dict[str, tuple[str, str]] = implemented_module_tests()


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
