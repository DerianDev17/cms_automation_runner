from pathlib import Path

import pytest

from cms_automation.utils.test_data import (
    CaseStatus,
    DataUnavailable,
    cleanup_runtime_csv_files,
    get_runtime_cards_csv,
    load_cases,
    validate_case,
)


def test_load_cases_reads_csv_for_module(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "cm14.csv").write_text(
        "description,card_number,expected_status\n"
        "tarjeta valida,1234567890123456,success\n",
        encoding="utf-8",
    )

    cases = load_cases("CM14", data_dir=data_dir, required_columns={"card_number"})

    assert cases == [
        {
            "description": "tarjeta valida",
            "card_number": "1234567890123456",
            "expected_status": "success",
        }
    ]


def test_load_cases_skips_when_file_is_missing(tmp_path):
    with pytest.raises(DataUnavailable, match="No existe fixture"):
        load_cases("CM14", data_dir=tmp_path, required_columns={"card_number"})


def test_validate_case_reports_missing_required_columns():
    with pytest.raises(DataUnavailable, match="columnas requeridas"):
        validate_case("CM14", {"description": "sin tarjeta"}, {"card_number"})


def test_validate_case_accepts_standard_statuses():
    case = validate_case(
        "WS02",
        {"description": "consulta default", "expected_status": "app_error"},
        set(),
    )

    assert case["expected_status"] == CaseStatus.APP_ERROR.value


def test_runtime_csv_files_are_isolated_and_cleaned(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "cms_automation.utils.test_data.tempfile.gettempdir",
        lambda: str(tmp_path),
    )
    monkeypatch.setenv("TEST_CARDS", "1111111111111111")
    first_path = Path(get_runtime_cards_csv())

    monkeypatch.setenv("TEST_CARDS", "2222222222222222")
    second_path = Path(get_runtime_cards_csv())

    assert first_path != second_path
    assert "1111111111111111" in first_path.read_text(encoding="utf-8")
    assert "2222222222222222" in second_path.read_text(encoding="utf-8")

    cleanup_runtime_csv_files()

    assert not first_path.exists()
    assert not second_path.exists()
