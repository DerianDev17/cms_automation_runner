"""Creacion y finalizacion segura de procesos de automatizacion."""

from __future__ import annotations

import os
import signal
import subprocess
from typing import Any


def process_group_options() -> dict[str, Any]:
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def terminate_process_tree(process: subprocess.Popen[str]) -> None:
    """Finaliza pytest y sus navegadores hijos; tolera procesos ya terminados."""
    if process.poll() is not None:
        return

    process_id = getattr(process, "pid", None)
    try:
        if process_id is None:
            process.terminate()
        elif os.name == "nt":
            completed = subprocess.run(
                ["taskkill", "/PID", str(process_id), "/T", "/F"],
                capture_output=True,
                check=False,
                timeout=10,
            )
            if completed.returncode != 0 and process.poll() is None:
                process.terminate()
        else:
            os.killpg(os.getpgid(process_id), signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(os.getpgid(process_id), signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        if process.poll() is None:
            process.terminate()
