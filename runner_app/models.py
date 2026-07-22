"""Modelos simples para el runner local del CMS."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class RunnerCredentials:
    entity_code: str
    entity_name: str
    username: str
    password: str
    office: str
    base_url: str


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


@dataclass
class ExecutionResult:
    case: ExcelCase
    target: ExecutionTarget
    status: str
    returncode: int | None = None
    stdout: str = ""
    stderr: str = ""
    evidence_dir: Path | None = None
    reason: str = ""


@dataclass
class RunSummary:
    run_id: str
    entity_code: str
    entity_name: str
    results: list[ExecutionResult] = field(default_factory=list)

