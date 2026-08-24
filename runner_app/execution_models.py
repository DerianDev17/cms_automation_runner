"""Modelos compartidos por la API y el motor de ejecuciones."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from .execution_history import ExecutionHistoryItem


SELECTOR_ACTIONS = {"fill", "click", "select", "assert"}
VALUE_ACTIONS = {"fill", "select"}
SENSITIVE_TARGET_PATTERN = re.compile(r"\b\d{6,}\b")


class CredentialsRequest(BaseModel):
    username: str = Field(default="", max_length=512)
    password: str = Field(default="", max_length=512)
    office: str = Field(default="", max_length=64)
    base_url: str = Field(default="", max_length=2_048)

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value: str) -> str:
        normalized = value.strip()
        if normalized and not normalized.lower().startswith(("http://", "https://")):
            raise ValueError("base_url debe usar http o https")
        return normalized

    def missing_execution_fields(self) -> list[str]:
        required = {
            "usuario": self.username,
            "clave": self.password,
            "oficina": self.office,
        }
        return [name for name, value in required.items() if not value.strip()]


class RunModuleRequest(BaseModel):
    module_code: str = Field(min_length=2, max_length=16)
    credentials: CredentialsRequest
    case_id: str | None = Field(default=None, max_length=256)
    test_cards: str = Field(default="", max_length=100_000)
    test_accounts: str = Field(default="", max_length=100_000)
    test_clients: str = Field(default="", max_length=100_000)

    @model_validator(mode="after")
    def validate_execution_credentials(self) -> "RunModuleRequest":
        missing = self.credentials.missing_execution_fields()
        if missing:
            raise ValueError(
                f"Credenciales obligatorias: {', '.join(missing)}"
            )
        return self


class ParseStepsRequest(BaseModel):
    description: str = Field(min_length=1, max_length=20_000)
    module_code: str = Field(default="", max_length=16, pattern=r"^[a-zA-Z0-9_-]*$")


class ParsedStepRequest(BaseModel):
    action: Literal[
        "fill",
        "click",
        "select",
        "navigate",
        "assert",
        "wait",
        "capture",
        "manual",
    ]
    selector: str | None = Field(default=None, max_length=2_000)
    target: str | None = Field(default=None, max_length=300)
    value: str | None = Field(default=None, max_length=4_000)
    frame_name: str | None = Field(default=None, max_length=128)
    retry_on_blur: bool = False
    wait_after_ms: int = Field(default=0, ge=0, le=30_000)
    description: str = Field(default="", max_length=1_000)

    @field_validator("target")
    @classmethod
    def validate_semantic_target(cls, value: str | None) -> str | None:
        normalized = (value or "").strip()
        if not normalized:
            return None
        if SENSITIVE_TARGET_PATTERN.search(normalized):
            raise ValueError(
                "El objetivo semántico no puede contener datos de prueba"
            )
        return normalized

    @model_validator(mode="after")
    def validate_action_requirements(self) -> "ParsedStepRequest":
        has_locator = bool((self.selector or "").strip() or self.target)
        if self.action in SELECTOR_ACTIONS and not has_locator:
            raise ValueError(
                f"La acción {self.action} requiere un selector obligatorio "
                "o un objetivo semántico"
            )
        if self.action in VALUE_ACTIONS and not (self.value or "").strip():
            raise ValueError(f"La acción {self.action} requiere un valor obligatorio")
        if self.action != "wait":
            return self
        try:
            wait_milliseconds = int(self.value or "2000")
        except ValueError as error:
            raise ValueError("El tiempo de espera debe ser numerico") from error
        if not 0 <= wait_milliseconds <= 120_000:
            raise ValueError("Cada espera debe estar entre 0 y 120000 ms")
        return self


class TestDataRequest(BaseModel):
    cards: str = Field(default="", max_length=100_000)
    accounts: str = Field(default="", max_length=100_000)
    clients: str = Field(default="", max_length=100_000)


class ExecuteStepsRequest(BaseModel):
    steps: list[ParsedStepRequest] = Field(min_length=1, max_length=100)
    module_code: str = Field(
        min_length=2,
        max_length=16,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )
    credentials: CredentialsRequest
    test_data: TestDataRequest | None = None

    @model_validator(mode="after")
    def validate_total_wait(self) -> "ExecuteStepsRequest":
        total_wait = sum(
            int(step.value or "2000")
            for step in self.steps
            if step.action == "wait"
        )
        if total_wait > 300_000:
            raise ValueError("La suma de esperas no puede superar 300000 ms")
        missing = self.credentials.missing_execution_fields()
        if missing:
            raise ValueError(
                f"Credenciales obligatorias: {', '.join(missing)}"
            )
        return self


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
