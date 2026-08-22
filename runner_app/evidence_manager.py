"""Gestion de carpetas y resumenes de evidencia del runner."""

from __future__ import annotations

import html
import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from .models import ExcelCase, ExecutionResult, RunSummary
from .paths import EVIDENCE_ROOT


DEFAULT_EVIDENCE_ROOT = EVIDENCE_ROOT


def create_run_id() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


class EvidenceManager:
    def __init__(self, root: str | Path = DEFAULT_EVIDENCE_ROOT) -> None:
        self.root = Path(root)

    def run_dir(self, run_id: str) -> Path:
        path = self.root / run_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def case_dir(self, run_id: str, case: ExcelCase, module: str) -> Path:
        path = self.run_dir(run_id) / case.identifier / module
        (path / "imagenes").mkdir(parents=True, exist_ok=True)
        (path / "videos").mkdir(parents=True, exist_ok=True)
        return path

    def upload_dir(self, run_id: str) -> Path:
        path = self.run_dir(run_id) / "input"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def write_case_logs(self, result: ExecutionResult) -> None:
        if result.evidence_dir is None:
            return
        (result.evidence_dir / "pytest_stdout.txt").write_text(result.stdout, encoding="utf-8")
        (result.evidence_dir / "pytest_stderr.txt").write_text(result.stderr, encoding="utf-8")

    def write_summary(self, summary: RunSummary) -> tuple[Path, Path]:
        run_dir = self.run_dir(summary.run_id)
        json_path = run_dir / "summary.json"
        html_path = run_dir / "summary.html"
        data = asdict(summary)
        json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        html_path.write_text(self._render_html(summary), encoding="utf-8")
        return json_path, html_path

    def _render_html(self, summary: RunSummary) -> str:
        rows = []
        for result in summary.results:
            evidence = str(result.evidence_dir or "")
            rows.append(
                "<tr>"
                f"<td>{html.escape(result.case.identifier)}</td>"
                f"<td>{html.escape(result.case.module)}</td>"
                f"<td>{html.escape(result.case.name)}</td>"
                f"<td>{html.escape(result.status)}</td>"
                f"<td>{html.escape(result.reason)}</td>"
                f"<td>{html.escape(evidence)}</td>"
                "</tr>"
            )
        return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Resumen CMS {html.escape(summary.run_id)}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; color: #1f2933; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #d8dee4; padding: 8px; text-align: left; vertical-align: top; }}
    th {{ background: #f3f6f8; }}
  </style>
</head>
<body>
  <h1>Resumen de ejecucion CMS</h1>
  <p><strong>Run:</strong> {html.escape(summary.run_id)}</p>
  <p><strong>Entidad:</strong> {html.escape(summary.entity_code)} - {html.escape(summary.entity_name)}</p>
  <table>
    <thead>
      <tr><th>Caso</th><th>Modulo</th><th>Nombre</th><th>Estado</th><th>Motivo</th><th>Evidencia</th></tr>
    </thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
</body>
</html>
"""
