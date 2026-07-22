"""Shim para importar `cms_automation` desde la carpeta del propio paquete.

Si la terminal esta ubicada en `cms_automation/`, Python busca un subdirectorio
llamado `cms_automation`. Este shim redirige la ruta del paquete al directorio
padre, donde viven `pages/`, `utils/`, `runner_app/` y el resto del proyecto.
"""

from __future__ import annotations

import sys
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parent.parent
__path__ = [str(_PROJECT_ROOT)]

if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))
