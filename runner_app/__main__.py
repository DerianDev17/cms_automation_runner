"""Entrada de consola para el runner web local."""

from __future__ import annotations

import os

import uvicorn

from .app import app


def main() -> None:
    port = int(os.getenv("CMS_RUNNER_PORT", "8010"))
    print(f"CMS Automation Runner disponible en http://127.0.0.1:{port}/")
    uvicorn.run(app, host="127.0.0.1", port=port)


if __name__ == "__main__":
    main()
