"""Contratos del asistente de automatización con aprendizaje aprobado."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator


AutomationAction = Literal[
    "fill",
    "click",
    "select",
    "navigate",
    "assert",
    "wait",
    "capture",
    "manual",
]
AutomationStepSource = Literal[
    "deterministic",
    "catalog",
    "semantic",
    "learned",
    "manual",
    "unknown",
]
SENSITIVE_NUMERIC_PATTERN = re.compile(r"\b\d{6,}\b")


class AutomationPlanRequest(BaseModel):
    description: str = Field(min_length=3, max_length=20_000)
    module_code: str = Field(
        min_length=2,
        max_length=16,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )

    @field_validator("module_code")
    @classmethod
    def normalize_module_code(cls, value: str) -> str:
        return value.strip().upper()


class AutomationPlanStep(BaseModel):
    index: int = Field(ge=1)
    action: AutomationAction
    selector: str | None = None
    target: str | None = Field(default=None, max_length=300)
    value: str | None = None
    frame_name: str | None = None
    retry_on_blur: bool = False
    wait_after_ms: int = Field(default=0, ge=0, le=30_000)
    description: str
    confidence: float = Field(ge=0, le=1)
    source: AutomationStepSource
    requires_review: bool
    warning: str | None = None


class AutomationPlanResponse(BaseModel):
    module_code: str
    steps: list[AutomationPlanStep]
    ready_to_execute: bool
    review_count: int = Field(ge=0)


class AutomationFeedbackRequest(BaseModel):
    module_code: str = Field(
        min_length=2,
        max_length=16,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )
    description: str = Field(min_length=3, max_length=1_000)
    action: AutomationAction
    selector: str = Field(min_length=1, max_length=2_000)
    approved: bool
    note: str = Field(default="", max_length=500)

    @field_validator("module_code")
    @classmethod
    def normalize_feedback_module(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("selector")
    @classmethod
    def normalize_selector(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("El selector no puede estar vacío")
        if SENSITIVE_NUMERIC_PATTERN.search(normalized):
            raise ValueError(
                "El selector no puede contener datos de prueba; usa un atributo estable"
            )
        return normalized


class LearnedAutomationRule(BaseModel):
    rule_id: str
    module_code: str
    normalized_description: str
    description: str
    action: AutomationAction
    selector: str
    approvals: int = Field(default=0, ge=0)
    rejections: int = Field(default=0, ge=0)
    note: str = ""
    updated_at: str

    @property
    def is_active(self) -> bool:
        return self.approvals > self.rejections


class AutomationFeedbackResponse(BaseModel):
    rule_id: str
    approvals: int
    rejections: int
    active: bool
    message: str


class AutomationLearningStats(BaseModel):
    total_rules: int
    active_rules: int
    approvals: int
    rejections: int
