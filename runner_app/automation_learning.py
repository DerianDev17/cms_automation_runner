"""Memoria local y auditable para selectores aprobados por QA."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from threading import RLock

from .automation_models import (
    AutomationAction,
    AutomationFeedbackRequest,
    AutomationFeedbackResponse,
    AutomationLearningStats,
    LearnedAutomationRule,
    SENSITIVE_NUMERIC_PATTERN,
)


logger = logging.getLogger(__name__)
NON_WORD_PATTERN = re.compile(r"[^a-z0-9_{}]+")
INSTRUCTION_NOISE_PATTERN = re.compile(
    r"\b(?:"
    r"hacer|dar|clic|click|presionar|oprimir|pulsar|"
    r"validar|verificar|confirmar|comprobar|asegurar|constatar|"
    r"seleccionar|elegir|escoger|ingresar|digitar|escribir|poner|"
    r"introducir|llenar|colocar|teclear|"
    r"boton|campo|opcion|que|se|muestre|mostrar|aparezca|"
    r"el|la|los|las|un|una|en|al|del"
    r")\b"
)


class AutomationLearningPersistenceError(RuntimeError):
    """La memoria no pudo confirmar una actualización en almacenamiento."""


def normalize_learning_description(description: str) -> str:
    decomposed = unicodedata.normalize("NFKD", description.strip().lower())
    without_accents = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    without_data = redact_learning_text(without_accents)
    without_instruction_noise = INSTRUCTION_NOISE_PATTERN.sub(" ", without_data)
    return " ".join(NON_WORD_PATTERN.sub(" ", without_instruction_noise).split())


def redact_learning_text(value: str) -> str:
    """Retira valores numéricos sensibles antes de persistir metadatos."""
    return SENSITIVE_NUMERIC_PATTERN.sub("{dato}", value.strip())


def _rule_id(module_code: str, action: str, normalized_description: str) -> str:
    payload = f"{module_code}|{action}|{normalized_description}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


class AutomationLearningStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._lock = RLock()
        self._rules: dict[str, LearnedAutomationRule] = {}
        self._load()

    def find(
        self,
        module_code: str,
        action: AutomationAction,
        description: str,
    ) -> LearnedAutomationRule | None:
        normalized = normalize_learning_description(description)
        normalized_module = module_code.upper()
        rule_id = _rule_id(normalized_module, action, normalized)
        with self._lock:
            rule = self._rules.get(rule_id)
            if rule:
                return rule.model_copy(deep=True) if rule.is_active else None

            equivalent_rules = [
                candidate
                for candidate in self._rules.values()
                if candidate.action == action
                and normalize_learning_description(candidate.description) == normalized
            ]
            local_rules = [
                candidate
                for candidate in equivalent_rules
                if candidate.module_code == normalized_module
            ]
            if local_rules:
                return self._consensus_rule(local_rules, minimum_modules=1)

            return self._consensus_rule(equivalent_rules, minimum_modules=2)

    @staticmethod
    def _consensus_rule(
        rules: list[LearnedAutomationRule],
        *,
        minimum_modules: int,
    ) -> LearnedAutomationRule | None:
        active_rules = [rule for rule in rules if rule.is_active]
        modules = {rule.module_code for rule in active_rules}
        selectors = {rule.selector for rule in active_rules}
        if len(modules) < minimum_modules or len(selectors) != 1:
            return None

        strongest = max(
            active_rules,
            key=lambda rule: (
                rule.approvals - rule.rejections,
                rule.approvals,
                rule.updated_at,
            ),
        )
        return strongest.model_copy(
            deep=True,
            update={
                "approvals": sum(rule.approvals for rule in active_rules),
                "rejections": sum(rule.rejections for rule in active_rules),
            },
        )

    def record(
        self,
        feedback: AutomationFeedbackRequest,
    ) -> AutomationFeedbackResponse:
        normalized = normalize_learning_description(feedback.description)
        rule_id = _rule_id(feedback.module_code, feedback.action, normalized)
        with self._lock:
            current = self._rules.get(rule_id)
            if current is None or current.selector != feedback.selector:
                candidate = LearnedAutomationRule(
                    rule_id=rule_id,
                    module_code=feedback.module_code,
                    normalized_description=normalized,
                    description=redact_learning_text(feedback.description),
                    action=feedback.action,
                    selector=feedback.selector,
                    updated_at=datetime.now().isoformat(),
                )
            else:
                candidate = current.model_copy(deep=True)
            candidate.approvals += int(feedback.approved)
            candidate.rejections += int(not feedback.approved)
            candidate.note = redact_learning_text(feedback.note)
            candidate.updated_at = datetime.now().isoformat()
            updated_rules = dict(self._rules)
            updated_rules[rule_id] = candidate
            self._persist(updated_rules)
            self._rules = updated_rules
            return AutomationFeedbackResponse(
                rule_id=rule_id,
                approvals=candidate.approvals,
                rejections=candidate.rejections,
                active=candidate.is_active,
                message=(
                    "Selector aprobado y disponible para nuevos planes"
                    if candidate.is_active
                    else "Selector registrado como no confiable"
                ),
            )

    def stats(self) -> AutomationLearningStats:
        with self._lock:
            rules = list(self._rules.values())
            return AutomationLearningStats(
                total_rules=len(rules),
                active_rules=sum(rule.is_active for rule in rules),
                approvals=sum(rule.approvals for rule in rules),
                rejections=sum(rule.rejections for rule in rules),
            )

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            raw_rules = payload.get("rules", []) if isinstance(payload, dict) else []
            if not isinstance(raw_rules, list):
                raise ValueError("La colección de reglas no es válida")
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            logger.warning("No se pudo cargar la memoria de automatización", exc_info=True)
            return

        rules: list[LearnedAutomationRule] = []
        requires_cleanup = False
        for raw_rule in raw_rules:
            try:
                rule = LearnedAutomationRule.model_validate(raw_rule)
            except (TypeError, ValueError):
                logger.warning("Se ignoró una regla de automatización inválida")
                requires_cleanup = True
                continue
            if SENSITIVE_NUMERIC_PATTERN.search(rule.selector):
                logger.warning(
                    "Se retiró una regla con datos de prueba incrustados en el selector"
                )
                requires_cleanup = True
                continue
            safe_description = redact_learning_text(rule.description)
            safe_note = redact_learning_text(rule.note)
            if safe_description != rule.description or safe_note != rule.note:
                rule = rule.model_copy(
                    update={"description": safe_description, "note": safe_note}
                )
                requires_cleanup = True
            rules.append(rule)
        self._rules = {rule.rule_id: rule for rule in rules}
        if requires_cleanup:
            try:
                self._persist()
            except AutomationLearningPersistenceError:
                logger.warning(
                    "La memoria se limpió en proceso, pero no pudo actualizarse en disco"
                )

    def _persist(
        self,
        rules: dict[str, LearnedAutomationRule] | None = None,
    ) -> None:
        persisted_rules = self._rules if rules is None else rules
        payload = {
            "version": 1,
            "rules": [
                rule.model_dump(mode="json")
                for rule in sorted(
                    persisted_rules.values(), key=lambda item: item.rule_id
                )
            ],
        }
        temporary_path = self.path.with_suffix(f"{self.path.suffix}.tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary_path.replace(self.path)
        except OSError as error:
            logger.exception("No se pudo guardar la memoria de automatización")
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                logger.warning(
                    "No se pudo retirar el archivo temporal de aprendizaje",
                    exc_info=True,
                )
            raise AutomationLearningPersistenceError(
                "No se pudo confirmar la memoria de automatización"
            ) from error
