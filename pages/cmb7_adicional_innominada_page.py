"""
Page Object para el módulo CMB7 – Tarjeta Adicional Innominada.
"""
from __future__ import annotations

import csv as csv_module
from pathlib import Path
from datetime import datetime

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.selectors import CommonSelectors, get_iframe_selector
from utils.test_data import get_runtime_cards_csv, DataUnavailable
from utils.exceptions import ElementNotFoundError


class CMB7AdicionalInnominadaPage(BaseWebFormsPage):
    """Modela la pantalla CMB7 – Tarjeta Adicional Innominada."""

    MODULE_CODE = "CMB7"

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cmb7()

    def _get_frame(self):
        return self.get_module_frame("CMB7", "#ctl00_maincontent_BtnConsultar")

    def buscar_tarjeta(self, numero_tarjeta: str) -> None:
        frame = self._get_frame()
        frame.fill("#ctl00_maincontent_TxtNumeroTarjeta", numero_tarjeta)
        frame.click("#ctl00_maincontent_BtnConsultar")
        self.page.wait_for_timeout(2_000)

    def solicitar_adicional(self) -> None:
        frame = self._get_frame()
        frame.click("#ctl00_maincontent_BtnAceptar")

    def capture_evidencia(self, label: str = "adicional") -> str:
        return self.capture_evidence("CMB7", label)

    def run_single(self) -> None:
        csv_path = get_runtime_cards_csv()
        if not csv_path:
            raise DataUnavailable("No hay tarjetas definidas en TEST_CARDS para CMB7")

        with open(csv_path, newline="") as f:
            reader = csv_module.DictReader(f)
            first = next(reader, None)
            if first is None or not first.get("card_number", "").strip():
                raise DataUnavailable("No se encontraron tarjetas en el CSV para CMB7")
            tarjeta = first["card_number"].strip()

        self.buscar_tarjeta(tarjeta)
        self.solicitar_adicional()
        self.capture_evidencia()
