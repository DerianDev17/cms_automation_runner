"""Planificador determinista que combina catálogo y aprendizaje aprobado."""

from __future__ import annotations

from .automation_learning import AutomationLearningStore
from .automation_models import (
    AutomationPlanRequest,
    AutomationPlanResponse,
    AutomationPlanStep,
)
from .step_parser import ActionStep, parse_description


SELECTOR_ACTIONS = {"fill", "click", "select", "assert"}
VALUE_ACTIONS = {"fill", "select"}


def _review_warning(step: ActionStep, has_locator: bool, has_value: bool) -> str | None:
    if step.action == "manual":
        return "Este paso es manual, condicional o externo; defínelo antes de ejecutar"
    if step.action in SELECTOR_ACTIONS and not has_locator:
        return "Define un objetivo visible o aprueba un selector verificable"
    if step.action in VALUE_ACTIONS and not has_value:
        return "Define el valor o dato de prueba que utilizará este paso"
    return None


def build_automation_plan(
    request: AutomationPlanRequest,
    store: AutomationLearningStore,
) -> AutomationPlanResponse:
    planned_steps: list[AutomationPlanStep] = []
    for index, parsed_step in enumerate(
        parse_description(request.description, request.module_code),
        start=1,
    ):
        learned_rule = store.find(
            request.module_code,
            parsed_step.action,  # type: ignore[arg-type]
            parsed_step.description,
        )
        selector = learned_rule.selector if learned_rule else parsed_step.selector
        has_selector = bool(selector and selector.strip())
        has_target = bool(parsed_step.target and parsed_step.target.strip())
        has_locator = has_selector or has_target
        has_value = bool(parsed_step.value and parsed_step.value.strip())
        warning = _review_warning(parsed_step, has_locator, has_value)

        if learned_rule:
            source = "learned"
            confidence = min(
                0.99,
                0.9 + (learned_rule.approvals * 0.03) - (learned_rule.rejections * 0.08),
            )
        elif parsed_step.action in {"navigate", "wait", "capture"}:
            source = "deterministic"
            confidence = 0.98
        elif parsed_step.action == "manual":
            source = "manual"
            confidence = 1.0
        elif has_selector:
            source = "catalog"
            confidence = 0.82
        elif has_target:
            source = "semantic"
            confidence = 0.72
        else:
            source = "unknown"
            confidence = 0.1

        planned_steps.append(
            AutomationPlanStep(
                index=index,
                action=parsed_step.action,  # type: ignore[arg-type]
                selector=selector,
                target=parsed_step.target,
                value=parsed_step.value,
                frame_name=parsed_step.frame_name,
                retry_on_blur=parsed_step.retry_on_blur,
                wait_after_ms=parsed_step.wait_after_ms,
                description=parsed_step.description,
                confidence=confidence,
                source=source,  # type: ignore[arg-type]
                requires_review=warning is not None,
                warning=warning,
            )
        )

    review_count = sum(step.requires_review for step in planned_steps)
    return AutomationPlanResponse(
        module_code=request.module_code,
        steps=planned_steps,
        ready_to_execute=bool(planned_steps) and review_count == 0,
        review_count=review_count,
    )
