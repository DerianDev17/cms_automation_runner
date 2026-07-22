from pathlib import Path

import pytest

from cms_automation.utils.test_data import (
    CaseStatus,
    DataUnavailable,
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
