import json
from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from runner_app.api.assistant import record_automation_feedback
from runner_app.automation_assistant import build_automation_plan
from runner_app.automation_learning import (
    AutomationLearningPersistenceError,
    AutomationLearningStore,
)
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


def test_semantic_button_target_builds_ready_step_without_css_guess(tmp_path):
    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM02",
            description="Hacer clic en 'Solicitar'",
        ),
        _store(tmp_path),
    )

    assert plan.ready_to_execute is True
    assert plan.steps[0].selector is None
    assert plan.steps[0].target == "Solicitar"
    assert plan.steps[0].source == "semantic"


def test_ambiguous_validation_still_requires_review(tmp_path):
    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM06",
            description="Validar que los cambios se apliquen correctamente",
        ),
        _store(tmp_path),
    )

    assert plan.ready_to_execute is False
    assert plan.steps[0].target is None
    assert plan.steps[0].requires_review is True


def test_manual_or_conditional_step_is_explicitly_blocked(tmp_path):
    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM10",
            description="Opcional: coordinar la entrega del archivo por SFTP",
        ),
        _store(tmp_path),
    )

    assert plan.ready_to_execute is False
    assert plan.steps[0].action == "manual"
    assert plan.steps[0].source == "manual"
    assert "manual" in (plan.steps[0].warning or "").lower()


def test_capture_step_is_deterministic_and_ready(tmp_path):
    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM35",
            description="Capturar la vista final como evidencia",
        ),
        _store(tmp_path),
    )

    assert plan.ready_to_execute is True
    assert plan.steps[0].action == "capture"
    assert plan.steps[0].source == "deterministic"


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


def test_learning_reuses_selector_for_equivalent_wording_in_same_module(tmp_path):
    store = _store(tmp_path)
    store.record(
        AutomationFeedbackRequest(
            module_code="CM14",
            description="Hacer clic en Guardar configuración",
            action="click",
            selector="#guardar-configuracion",
            approved=True,
        )
    )

    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM14",
            description="Presionar el botón Guardar configuracion",
        ),
        store,
    )

    assert plan.ready_to_execute is True
    assert plan.steps[0].selector == "#guardar-configuracion"
    assert plan.steps[0].source == "learned"


def test_learning_generalizes_to_another_module_after_qa_consensus(tmp_path):
    store = _store(tmp_path)
    first_feedback = AutomationFeedbackRequest(
        module_code="CM14",
        description="Hacer clic en Guardar configuración",
        action="click",
        selector="#guardar-configuracion",
        approved=True,
    )
    store.record(first_feedback)

    before_consensus = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM85",
            description="Oprimir Guardar configuración",
        ),
        store,
    )
    store.record(
        first_feedback.model_copy(
            update={
                "module_code": "CM60",
                "description": "Presionar el botón Guardar configuracion",
            }
        )
    )

    after_consensus = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM85",
            description="Oprimir Guardar configuración",
        ),
        store,
    )

    assert before_consensus.steps[0].selector is None
    assert before_consensus.steps[0].source == "semantic"
    assert after_consensus.ready_to_execute is True
    assert after_consensus.steps[0].selector == "#guardar-configuracion"
    assert after_consensus.steps[0].source == "learned"


def test_learning_does_not_generalize_conflicting_module_selectors(tmp_path):
    store = _store(tmp_path)
    for module_code, selector in (("CM14", "#guardar-a"), ("CM60", "#guardar-b")):
        store.record(
            AutomationFeedbackRequest(
                module_code=module_code,
                description="Presionar Guardar configuración",
                action="click",
                selector=selector,
                approved=True,
            )
        )

    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM85",
            description="Hacer clic en Guardar configuracion",
        ),
        store,
    )

    assert plan.steps[0].selector is None
    assert plan.steps[0].source == "semantic"


def test_learning_keeps_legacy_rules_reusable_after_normalization_change(tmp_path):
    memory_path = tmp_path / "runtime" / "assistant.json"
    memory_path.parent.mkdir(parents=True)
    memory_path.write_text(
        json.dumps(
            {
                "version": 1,
                "rules": [
                    {
                        "rule_id": "legacy-description-id",
                        "module_code": "CM14",
                        "normalized_description": "hacer clic en guardar configuracion",
                        "description": "Hacer clic en Guardar configuración",
                        "action": "click",
                        "selector": "#guardar-configuracion",
                        "approvals": 1,
                        "rejections": 0,
                        "note": "",
                        "updated_at": "2026-08-22T10:00:00",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    plan = build_automation_plan(
        AutomationPlanRequest(
            module_code="CM14",
            description="Presionar Guardar configuracion",
        ),
        AutomationLearningStore(memory_path),
    )

    assert plan.ready_to_execute is True
    assert plan.steps[0].selector == "#guardar-configuracion"
    assert plan.steps[0].source == "learned"


def test_learning_memory_redacts_numeric_test_data(tmp_path):
    memory_path = tmp_path / "runtime" / "assistant.json"
    store = AutomationLearningStore(memory_path)

    store.record(
        AutomationFeedbackRequest(
            module_code="CM35",
            description="Validar la tarjeta 4232160000000001",
            action="assert",
            selector="#resultado-final",
            approved=True,
            note="Cuenta revisada 1234567890",
        )
    )

    persisted = memory_path.read_text(encoding="utf-8")
    payload = json.loads(persisted)

    assert "4232160000000001" not in persisted
    assert "1234567890" not in persisted
    assert payload["rules"][0]["description"] == "Validar la tarjeta {dato}"
    assert payload["rules"][0]["note"] == "Cuenta revisada {dato}"


def test_learning_feedback_rejects_selector_with_test_data():
    with pytest.raises(ValidationError, match="datos de prueba"):
        AutomationFeedbackRequest(
            module_code="CM35",
            description="Validar la tarjeta",
            action="assert",
            selector="text=4232160000000001",
            approved=True,
        )


def test_loading_legacy_memory_removes_sensitive_values(tmp_path):
    memory_path = tmp_path / "runtime" / "assistant.json"
    memory_path.parent.mkdir(parents=True)
    memory_path.write_text(
        json.dumps(
            {
                "version": 1,
                "rules": [
                    {
                        "rule_id": "safe-rule",
                        "module_code": "CM35",
                        "normalized_description": "validar tarjeta {dato}",
                        "description": "Validar tarjeta 4232160000000001",
                        "action": "assert",
                        "selector": "#resultado-final",
                        "approvals": 1,
                        "rejections": 0,
                        "note": "Cuenta 1234567890",
                        "updated_at": "2026-08-22T10:00:00",
                    },
                    {
                        "rule_id": "unsafe-rule",
                        "module_code": "CM35",
                        "normalized_description": "validar tarjeta",
                        "description": "Selector dependiente de datos",
                        "action": "assert",
                        "selector": "text=4232160000000001",
                        "approvals": 1,
                        "rejections": 0,
                        "note": "",
                        "updated_at": "2026-08-22T10:00:00",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    store = AutomationLearningStore(memory_path)
    persisted = memory_path.read_text(encoding="utf-8")

    assert store.stats().total_rules == 1
    assert "4232160000000001" not in persisted
    assert "1234567890" not in persisted


def test_learning_write_failure_keeps_previous_rule_state(monkeypatch, tmp_path):
    memory_path = tmp_path / "runtime" / "assistant.json"
    store = AutomationLearningStore(memory_path)
    feedback = AutomationFeedbackRequest(
        module_code="CM35",
        description="Validar resumen de costos",
        action="assert",
        selector="#resumen-costos",
        approved=True,
    )
    store.record(feedback)

    def fail_replace(self, target):
        raise OSError("disco lleno")

    monkeypatch.setattr(Path, "replace", fail_replace)

    with pytest.raises(AutomationLearningPersistenceError):
        store.record(feedback.model_copy(update={"approved": False}))

    stats = store.stats()
    assert stats.approvals == 1
    assert stats.rejections == 0
    assert stats.active_rules == 1
    assert not memory_path.with_suffix(".json.tmp").exists()


def test_learning_api_reports_storage_failure_as_unavailable(tmp_path, monkeypatch):
    store = _store(tmp_path)
    feedback = AutomationFeedbackRequest(
        module_code="CM35",
        description="Validar resumen de costos",
        action="assert",
        selector="#resumen-costos",
        approved=True,
    )

    def fail_record(_feedback):
        raise AutomationLearningPersistenceError("disco no disponible")

    monkeypatch.setattr(store, "record", fail_record)

    with pytest.raises(HTTPException) as exc_info:
        record_automation_feedback(feedback, store)

    assert exc_info.value.status_code == 503
    assert "guardar" in str(exc_info.value.detail).lower()
