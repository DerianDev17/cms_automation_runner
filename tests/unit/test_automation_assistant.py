from runner_app.automation_assistant import build_automation_plan
from runner_app.automation_learning import AutomationLearningStore
from runner_app.automation_models import (
    AutomationFeedbackRequest,
    AutomationPlanRequest,
)


def _store(tmp_path) -> AutomationLearningStore:
    return AutomationLearningStore(tmp_path / "runtime" / "assistant.json")


def test_generic_validation_requires_review_instead_of_guessing_selector(tmp_path):
    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM35",
            description="Validar que se muestre el resultado final",
        ),
        _store(tmp_path),
    )

    assert plan.ready_to_execute is False
    assert plan.review_count == 1
    assert plan.steps[0].selector is None
    assert plan.steps[0].source == "unknown"


def test_catalog_selector_builds_a_ready_click_step(tmp_path):
    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM35",
            description="Hacer clic en Imprimir",
        ),
        _store(tmp_path),
    )

    assert plan.ready_to_execute is True
    assert plan.steps[0].source == "catalog"
    assert plan.steps[0].selector is not None


def test_approved_feedback_is_persisted_and_reused(tmp_path):
    memory_path = tmp_path / "runtime" / "assistant.json"
    store = AutomationLearningStore(memory_path)
    feedback = AutomationFeedbackRequest(
        module_code="CM35",
        description="Validar que se muestre el resultado final",
        action="assert",
        selector="#resultado-final",
        approved=True,
        note="Confirmado por QA",
    )

    response = store.record(feedback)
    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM35",
            description="Validar que se muestre el resultado final",
        ),
        AutomationLearningStore(memory_path),
    )

    assert response.active is True
    assert plan.ready_to_execute is True
    assert plan.steps[0].selector == "#resultado-final"
    assert plan.steps[0].source == "learned"
    assert plan.steps[0].confidence >= 0.9


def test_rejected_feedback_deactivates_a_learned_rule(tmp_path):
    store = _store(tmp_path)
    approved = AutomationFeedbackRequest(
        module_code="CM35",
        description="Validar resumen de costos",
        action="assert",
        selector="#resumen-costos",
        approved=True,
    )
    store.record(approved)
    store.record(approved.model_copy(update={"approved": False}))

    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM35",
            description="Validar resumen de costos",
        ),
        store,
    )
    stats = store.stats()

    assert plan.ready_to_execute is False
    assert plan.steps[0].source == "unknown"
    assert stats.total_rules == 1
    assert stats.active_rules == 0
    assert stats.approvals == 1
    assert stats.rejections == 1
