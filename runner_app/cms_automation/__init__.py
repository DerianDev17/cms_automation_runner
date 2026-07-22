"""Shim para ejecutar `python -m cms_automation.runner_app` desde `runner_app/`.

Cuando la terminal esta dentro de `cms_automation/runner_app`, Python solo ve
esa carpeta en `sys.path`. Este shim apunta el paquete `cms_automation` al
directorio real del proyecto.
"""

from __future__ import annotations

from pathlib import Path


__path__ = [str(Path(__file__).resolve().parents[2])]
