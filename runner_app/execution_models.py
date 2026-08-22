"""Modelos compartidos por la API y el motor de ejecuciones."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from .execution_history import ExecutionHistoryItem


class CredentialsRequest(BaseModel):
    username: str = ""
    password: str = ""
    office: str = ""
    base_url: str = ""


class RunModuleRequest(BaseModel):
    module_code: str
    credentials: CredentialsRequest
    case_id: str | None = None
    test_cards: str = ""
    test_accounts: str = ""
    test_clients: str = ""


class RunModuleResponse(ExecutionHistoryItem):
    stdout: str
    stderr: str


ExecutionJobState = Literal[
    "QUEUED",
    "RUNNING",
    "CANCELLING",
    "COMPLETED",
    "FAILED",
    "CANCELLED",
]


class ExecutionJobResponse(BaseModel):
    job_id: str
    state: ExecutionJobState
    module_code: str
    case_id: str | None = None
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    result: RunModuleResponse | None = None
    error: str | None = None

