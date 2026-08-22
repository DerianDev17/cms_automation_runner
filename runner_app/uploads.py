"""Validacion y escritura segura de archivos recibidos por la API."""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterator
from zipfile import BadZipFile, ZipFile, is_zipfile

from fastapi import UploadFile


UPLOAD_CHUNK_BYTES = 1024 * 1024
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_XLSX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024


class UploadValidationError(ValueError):
    def __init__(self, message: str, *, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def copy_upload_to_path(
    upload: UploadFile,
    destination: Path,
    *,
    max_bytes: int | None = None,
) -> int:
    """Copia por bloques, limita el tamano y elimina cualquier archivo parcial."""
    upload_limit = MAX_UPLOAD_BYTES if max_bytes is None else max_bytes
    written = 0
    try:
        with destination.open("wb") as destination_file:
            while chunk := upload.file.read(UPLOAD_CHUNK_BYTES):
                written += len(chunk)
                if written > upload_limit:
                    raise UploadValidationError(
                        f"El archivo supera el limite de {upload_limit // (1024 * 1024)} MB",
                        status_code=413,
                    )
                destination_file.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return written


def validate_xlsx_archive(path: Path) -> None:
    """Comprueba que el archivo sea XLSX y evita archivos comprimidos expansivos."""
    if not is_zipfile(path):
        raise UploadValidationError("El archivo no es un Excel .xlsx valido")

    try:
        with ZipFile(path) as archive:
            names = set(archive.namelist())
            if "[Content_Types].xml" not in names or "xl/workbook.xml" not in names:
                raise UploadValidationError("El archivo no es un Excel .xlsx valido")
            uncompressed_size = sum(info.file_size for info in archive.infolist())
            if uncompressed_size > MAX_XLSX_UNCOMPRESSED_BYTES:
                raise UploadValidationError(
                    "El contenido descomprimido del Excel es demasiado grande",
                    status_code=413,
                )
    except BadZipFile as error:
        raise UploadValidationError("El archivo no es un Excel .xlsx valido") from error


@contextmanager
def staged_xlsx_upload(upload: UploadFile, *, prefix: str) -> Iterator[Path]:
    """Valida y expone temporalmente un XLSX, cerrando siempre el archivo recibido."""
    if not upload.filename or not upload.filename.lower().endswith(".xlsx"):
        upload.file.close()
        raise UploadValidationError("Debe subir un archivo .xlsx")

    try:
        with TemporaryDirectory(prefix=prefix) as temporary_dir:
            destination = Path(temporary_dir) / Path(upload.filename).name
            copy_upload_to_path(upload, destination)
            validate_xlsx_archive(destination)
            yield destination
    finally:
        upload.file.close()


def replace_file_atomically(source: Path, destination: Path) -> None:
    """Publica un archivo validado sin dejar el destino a medio escribir."""
    os.replace(source, destination)
