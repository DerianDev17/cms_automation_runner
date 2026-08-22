from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from fastapi import HTTPException, UploadFile
from openpyxl import Workbook

from cms_automation.runner_app import uploads
from cms_automation.runner_app.api import data, excel_upload, testdata_upload
from cms_automation.runner_app.uploads import (
    UploadValidationError,
    copy_upload_to_path,
)


def _workbook_bytes(rows: list[list[str]]) -> bytes:
    stream = BytesIO()
    workbook = Workbook()
    worksheet = workbook.active
    for row in rows:
        worksheet.append(row)
    workbook.save(stream)
    workbook.close()
    return stream.getvalue()


def test_copy_upload_rejects_oversize_and_removes_partial_file(tmp_path):
    destination = tmp_path / "large.csv"
    upload = UploadFile(filename="large.csv", file=BytesIO(b"12345"))

    with pytest.raises(UploadValidationError) as exc_info:
        copy_upload_to_path(upload, destination, max_bytes=4)

    assert exc_info.value.status_code == 413
    assert not destination.exists()


def test_excel_preview_rejects_fake_xlsx_and_closes_upload():
    upload = UploadFile(filename="plan.xlsx", file=BytesIO(b"not-a-real-workbook"))

    with pytest.raises(HTTPException) as exc_info:
        excel_upload.preview_excel(upload)

    assert exc_info.value.status_code == 400
    assert upload.file.closed


def test_fixture_upload_rejects_path_like_module_and_closes_upload(monkeypatch, tmp_path):
    monkeypatch.setattr(data, "DATA_DIR", tmp_path)
    upload = UploadFile(filename="fixture.csv", file=BytesIO(b"id,value\n1,ok\n"))

    with pytest.raises(HTTPException) as exc_info:
        data.upload_data("../outside", upload)

    assert exc_info.value.status_code == 400
    assert upload.file.closed
    assert list(tmp_path.iterdir()) == []


def test_invalid_fixture_does_not_replace_existing_file(monkeypatch, tmp_path):
    monkeypatch.setattr(data, "DATA_DIR", tmp_path)
    existing = tmp_path / "cm35.csv"
    existing.write_text("id,value\n1,original\n", encoding="utf-8")
    upload = UploadFile(filename="fixture.csv", file=BytesIO(b"\xff\xfeinvalid"))

    with pytest.raises(HTTPException) as exc_info:
        data.upload_data("CM35", upload)

    assert exc_info.value.status_code == 400
    assert existing.read_text(encoding="utf-8") == "id,value\n1,original\n"
    assert not list(tmp_path.glob("*.upload"))
    assert upload.file.closed


def test_testdata_excel_is_processed_in_temporary_storage(monkeypatch, tmp_path):
    temporary_paths: list[Path] = []

    def isolated_temporary_directory(*, prefix: str):
        temporary = TemporaryDirectory(prefix=prefix, dir=tmp_path)
        temporary_paths.append(Path(temporary.name))
        return temporary

    monkeypatch.setattr(uploads, "TemporaryDirectory", isolated_temporary_directory)
    content = _workbook_bytes(
        [
            ["tarjeta", "cuenta", "cedula"],
            ["1234567890123456", "123456", "1712345678"],
        ]
    )
    upload = UploadFile(filename="datos.xlsx", file=BytesIO(content))

    result = testdata_upload.parse_test_data(upload)

    assert result["total_rows"] == 1
    assert result["cards"] == ["1234567890123456"]
    assert result["accounts"] == ["123456"]
    assert result["clients"] == ["1712345678"]
    assert upload.file.closed
    assert temporary_paths and all(not path.exists() for path in temporary_paths)
