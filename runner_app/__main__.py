"""Entrada de consola para el runner web local."""

from __future__ import annotations

import argparse
import os
from collections.abc import Sequence

import uvicorn


def _valid_port(value: str) -> int:
    port = int(value)
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("el puerto debe estar entre 1 y 65535")
    return port


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inicia CMS Automation Runner")
    parser.add_argument(
        "--host",
        default=os.getenv("CMS_RUNNER_HOST", "127.0.0.1"),
        help="Interfaz de red (por defecto: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        default=os.getenv("CMS_RUNNER_PORT", "8010"),
        type=_valid_port,
        help="Puerto HTTP (por defecto: 8010)",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Reinicia el servidor al detectar cambios",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    app_import_path = f"{__package__}.app:app"
    display_host = "127.0.0.1" if args.host == "0.0.0.0" else args.host
    print(f"CMS Automation Runner disponible en http://{display_host}:{args.port}/")
    if args.host == "0.0.0.0":
        print("Advertencia: el runner quedara accesible desde la red local.")
    uvicorn.run(
        app_import_path,
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


if __name__ == "__main__":
    main()
