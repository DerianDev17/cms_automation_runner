"""API del asistente de automatización y su memoria aprobada."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from ..automation_assistant import build_automation_plan
from ..automation_learning import (
    AutomationLearningPersistenceError,
    AutomationLearningStore,
)
from ..automation_models import (
    AutomationFeedbackRequest,
    AutomationFeedbackResponse,
    AutomationLearningStats,
    AutomationPlanRequest,
    AutomationPlanResponse,
)
from ..paths import AUTOMATION_MEMORY_PATH


router = APIRouter(prefix="/assistant")
ASSISTANT_STORE = AutomationLearningStore(AUTOMATION_MEMORY_PATH)


def get_assistant_store() -> AutomationLearningStore:
    return ASSISTANT_STORE


@router.post("/plan", response_model=AutomationPlanResponse)
def create_automation_plan(
    body: AutomationPlanRequest,
    store: Annotated[AutomationLearningStore, Depends(get_assistant_store)],
) -> AutomationPlanResponse:
    return build_automation_plan(body, store)


@router.post("/feedback", response_model=AutomationFeedbackResponse)
def record_automation_feedback(
    body: AutomationFeedbackRequest,
    store: Annotated[AutomationLearningStore, Depends(get_assistant_store)],
) -> AutomationFeedbackResponse:
    try:
        return store.record(body)
    except AutomationLearningPersistenceError as error:
        raise HTTPException(
            status_code=503,
            detail="No se pudo guardar el aprendizaje; intenta nuevamente",
        ) from error


@router.get("/stats", response_model=AutomationLearningStats)
def get_automation_learning_stats(
    store: Annotated[AutomationLearningStore, Depends(get_assistant_store)],
) -> AutomationLearningStats:
    return store.stats()
