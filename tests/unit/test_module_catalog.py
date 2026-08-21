from pathlib import Path

from runner_app.api.modules import MODULES_DATA
from runner_app.execution_catalog import (
    target_for_module,
    test_cases_for_module as discover_test_cases_for_module,
)
from runner_app.module_catalog import MODULE_CATALOG, module_api_data


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_module_catalog_has_unique_codes_and_existing_test_files():
    codes = [module.code for module in MODULE_CATALOG]

    assert len(codes) == len(set(codes))
    for module in MODULE_CATALOG:
        if module.implemented:
            assert module.test_path is not None
            assert (PROJECT_ROOT / module.test_path).is_file()
        else:
            assert module.test_path is None
            assert module.marker is None


def test_api_and_execution_catalog_share_canonical_module_data():
    assert MODULES_DATA == module_api_data()

    for module in MODULE_CATALOG:
        target = target_for_module(module.code)
        assert target.test_path == module.test_path
        assert target.marker == module.marker


def test_all_catalog_markers_are_registered_in_pytest_config():
    pytest_config = (PROJECT_ROOT / "pytest.ini").read_text(encoding="utf-8")

    for module in MODULE_CATALOG:
        if module.marker:
            assert f"    {module.marker}:" in pytest_config


def test_cm35_is_executable_from_the_module_runner():
    target = target_for_module("cm35")
    cases = discover_test_cases_for_module("CM35")

    assert target.implemented is True
    assert target.test_path == "tests/e2e/test_cm35_parametros_costos.py"
    assert [case.case_id for case in cases] == ["test_cm35_parametros_costos"]
