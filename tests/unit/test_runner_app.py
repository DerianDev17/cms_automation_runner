from pathlib import Path
import subprocess

from cms_automation.runner_app.evidence_manager import EvidenceManager
from cms_automation.runner_app.excel_loader import detect_module, load_excel_cases
from cms_automation.runner_app.execution_catalog import build_execution_plan, target_for_module
from cms_automation.runner_app.models import ExcelCase, RunnerCredentials
from cms_automation.runner_app.pytest_runner import PytestRunner, mask_secret


def _case(module: str = "CM85") -> ExcelCase:
    return ExcelCase(
        identifier="CP-ENTIDAD-CMS-030",
        module=module,
        name=f"{module}. Caso de prueba",
        description="descripcion",
        expected_result="esperado",
        source_status="NUEVO",
        row_number=42,
    )


def test_excel_loader_extracts_cases_from_current_workbook():
    cases = load_excel_cases("GTI-ADC-FOR-2. Guion y registro de Pruebas CMS.xlsx")

    assert len(cases) == 38
    assert cases[0].identifier == "CP-ENTIDAD-CMS-001"
    assert cases[0].module == "CM01"
    assert any(case.module == "WS02" for case in cases)


def test_detect_module_supports_standard_and_alpha_codes():
    assert detect_module("CM85. Reporte de Tarjetas Emitidas") == "CM85"
    assert detect_module("CMB6. Impresion de tarjetas") == "CMB6"
    assert detect_module("WS02 Consulta de Transacciones Switch CMS") == "WS02"


def test_execution_catalog_marks_implemented_and_not_implemented_cases():
    implemented = target_for_module("CM85")
    pending = target_for_module("CM99")

    assert implemented.implemented is True
    assert implemented.test_path == "tests/e2e/test_cm85_reporte_tarjetas_emitidas.py"
    assert pending.implemented is False
    assert pending.reason == "N/A - no automatizado"


def test_build_execution_plan_keeps_case_order():
    cases = [_case("CM85"), _case("CM99")]

    plan = build_execution_plan(cases)

    assert [case.module for case, _target in plan] == ["CM85", "CM99"]
    assert [target.implemented for _case, target in plan] == [True, False]


def test_evidence_manager_creates_case_structure_and_summary(tmp_path):
    manager = EvidenceManager(tmp_path)
    case = _case("CM85")
    case_dir = manager.case_dir("run-1", case, "CM85")

    assert (case_dir / "imagenes").is_dir()
    assert (case_dir / "videos").is_dir()

    result = PytestRunner(
        cwd=Path.cwd(),
        evidence_manager=manager,
        command_runner=lambda *args, **kwargs: subprocess.CompletedProcess(
            args=args[0], returncode=0, stdout="1 passed", stderr=""
        ),
    ).run_case(
        run_id="run-1",
        case=case,
        target=target_for_module("CM85"),
        credentials=RunnerCredentials(
            entity_code="205",
            entity_name="CB",
            username="tester",
            password="secret",
            office="0001",
            base_url="https://cms.example",
        ),
    )

    assert result.status == "COMPLETO"
    assert (case_dir / "pytest_stdout.txt").read_text(encoding="utf-8") == "1 passed"


def test_pytest_runner_masks_password_from_output(tmp_path):
    manager = EvidenceManager(tmp_path)

    def fake_run(*args, **kwargs):
        assert kwargs["env"]["ADMIN_PASS"] == "super-secret"
        return subprocess.CompletedProcess(
            args=args[0],
            returncode=1,
            stdout="login failed for super-secret",
            stderr="super-secret in stderr",
        )

    result = PytestRunner(
        cwd=Path.cwd(),
        evidence_manager=manager,
        command_runner=fake_run,
    ).run_case(
        run_id="run-2",
        case=_case("CM85"),
        target=target_for_module("CM85"),
        credentials=RunnerCredentials(
            entity_code="205",
            entity_name="CB",
            username="tester",
            password="super-secret",
            office="0001",
            base_url="https://cms.example",
        ),
    )

    assert "super-secret" not in result.stdout
    assert "super-secret" not in result.stderr
    assert "***" in result.stdout


def test_pytest_runner_rejects_zero_collected_as_automation_error():
    stdout = "collected 0 items\n\n============================ no tests ran in 0.01s ============================"

    status = PytestRunner._status_from_pytest(0, stdout, "")

    assert status == "AUTOMATION_ERROR"


def test_mask_secret_handles_empty_values():
    assert mask_secret("abc", "") == "abc"
