"""
Page Object para el módulo CM02 – Solicitud Tarjeta Adicional.
"""
from __future__ import annotations

import csv as csv_module
from pathlib import Path
from datetime import datetime

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.selectors import CommonSelectors, get_iframe_selector
from utils.test_data import get_runtime_clients, get_runtime_cards_csv, DataUnavailable
from utils.exceptions import ElementNotFoundError


class CM02AdicionalPage(BaseWebFormsPage):
    """Modela la pantalla CM02 – Solicitud Tarjeta Adicional."""

    MODULE_CODE = "CM02"

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm02()

    def _get_frame(self):
        return self.get_module_frame("CM02", "#ctl00_maincontent_BtnConsultar")

    def buscar_cliente(self, identificacion: str) -> None:
        frame = self._get_frame()
        frame.fill("#ctl00_maincontent_TxtIdentificacion", identificacion)

    def buscar_tarjeta(self, numero: str) -> None:
        frame = self._get_frame()
        frame.fill("#ctl00_maincontent_TxtNumeroTarjeta", numero)

    def solicitar_adicional(self) -> None:
        frame = self._get_frame()
        frame.click("#ctl00_maincontent_BtnConsultar")
        self.page.wait_for_timeout(2_000)
        frame.click("#ctl00_maincontent_BtnAceptar")

    def capture_evidencia(self, label: str = "solicitud") -> str:
        return self.capture_evidence("CM02", label)

    def run_single(self) -> None:
        clients = get_runtime_clients()
        if not clients:
            raise DataUnavailable("No hay clientes definidos en TEST_CLIENTS para CM02")
        cliente = clients[0]

        csv_path = get_runtime_cards_csv()
        if not csv_path:
            raise DataUnavailable("No hay tarjetas definidas en TEST_CARDS para CM02")

        with open(csv_path, newline="") as f:
            reader = csv_module.DictReader(f)
            first = next(reader, None)
            if first is None or not first.get("card_number", "").strip():
                raise DataUnavailable("No se encontraron tarjetas en el CSV para CM02")
            tarjeta = first["card_number"].strip()

        self.buscar_cliente(cliente)
        self.buscar_tarjeta(tarjeta)
        self.solicitar_adicional()
        self.capture_evidencia()
