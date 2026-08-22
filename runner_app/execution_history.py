"""Persistencia liviana del historial junto a las evidencias de cada ejecución."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from .evidence_retention import prune_completed_evidence_runs
from .paths import EVIDENCE_ROOT


class ExecutionHistoryItem(BaseModel):
    run_id: str
    module_code: str
    status: str
    returncode: int
    evidence_path: str | None = None
    timestamp: str
    case_id: str | None = None


class ExecutionHistoryStore:
    """Guarda metadatos pequeños; stdout y stderr permanecen en sus archivos."""

    def __init__(
        self,
        evidence_root: str | Path = EVIDENCE_ROOT,
        *,
        max_runs: int | None = None,
    ) -> None:
        self.evidence_root = Path(evidence_root)
        self.max_runs = max_runs

    def record(self, item: ExecutionHistoryItem) -> None:
        run_dir = self.evidence_root / item.run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        summary_path = run_dir / "summary.json"
        payload = self._read_payload(summary_path)
        results = payload.get("results", [])
        results.append(item.model_dump(mode="json"))
        updated = {
            "version": 1,
            "run_id": item.run_id,
            "timestamp": item.timestamp,
            "results": results,
        }
        temporary_path = summary_path.with_suffix(".json.tmp")
        temporary_path.write_text(
            json.dumps(updated, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary_path.replace(summary_path)
        if self.max_runs is not None:
            prune_completed_evidence_runs(self.evidence_root, self.max_runs)

    def list(self, limit: int) -> list[ExecutionHistoryItem]:
        if not self.evidence_root.exists():
            return []

        items: list[ExecutionHistoryItem] = []
        for summary_path in self.evidence_root.glob("*/summary.json"):
            payload = self._read_payload(summary_path)
            for raw_item in payload.get("results", []):
                try:
                    items.append(ExecutionHistoryItem.model_validate(raw_item))
                except (TypeError, ValueError):
                    continue

        items.sort(key=lambda item: item.timestamp)
        return items[-limit:]

    @staticmethod
    def _read_payload(summary_path: Path) -> dict[str, object]:
        if not summary_path.exists():
            return {"results": []}
        try:
            payload = json.loads(summary_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {"results": []}
        if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
            return {"results": []}
        return payload
