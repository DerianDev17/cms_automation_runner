"""Modelos simples para el runner local del CMS."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExcelCase:
    identifier: str
    module: str
    name: str
    description: str
    expected_result: str
    source_status: str
    row_number: int


@dataclass(frozen=True)
class ExecutionTarget:
    module: str
    test_path: str | None
    marker: str | None
    implemented: bool
    reason: str = ""
