"""
Page Object para el modulo CM10 - Emision de Tarjetas.
"""
from __future__ import annotations

import os
from datetime import datetime

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError


class CM10EmisionPage(BaseWebFormsPage):
    """Modela la pantalla CM10 - Emision de Tarjetas."""

    MODULE_CODE = "CM10"
    DATE_SELECTORS = [
        "#ctl00_maincontent_GMFechaEmision",
        "#ctl00_maincontent_GTMFechaEmision",
        "#ctl00_maincontent_TxtFechaEmision",
        "input[id*='FechaEmision']",
    ]
    PROCESS_BUTTON_SELECTORS = [
        "#ctl00_maincontent_BtnProcesar",
        "input[type='submit'][value='Procesar']",
    ]
    SUCCESS_TEXTS = [
        "PROCESO DE EMISION TERMINADO SIN ERRORES",
        "PROCESO DE EMISION TERMINADO",
    ]

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm10()

    def _get_frame(self):
        return self.get_module_frame("CM10", "body")

    def _first_visible(self, frame, selectors: list[str]):
        for selector in selectors:
            loc = frame.locator(selector).first
            try:
                if loc.count() > 0 and loc.is_visible():
                    return loc
            except Exception:
                continue
        return None

    def configurar_emision(self, fecha_emision: str | None = None) -> str:
        frame = self._get_frame()
        fecha = (
            fecha_emision
            or os.getenv("CM10_FECHA_EMISION", "").strip()
            or datetime.now().strftime("%Y/%m/%d")
        )
        fecha_input = self._first_visible(frame, self.DATE_SELECTORS)
        if fecha_input is not None:
            fecha_input.fill(fecha)
            frame.wait_for_timeout(500)
        return fecha

    def procesar(self) -> str | None:
        frame = self._get_frame()
        btn = self._first_visible(frame, self.PROCESS_BUTTON_SELECTORS)
        if btn is None:
            raise ElementNotFoundError("CM10 no encontro el boton Procesar")
        btn.wait_for(state="visible", timeout=15_000)
        return self.click_and_capture_popup(btn, "CM10", "tarjetas_emitidas", timeout=30_000)

    def mensaje_resultado(self) -> str:
        frame = self._get_frame()
        for text in self.SUCCESS_TEXTS:
            try:
                frame.locator(f"text={text}").first.wait_for(timeout=30_000)
                break
            except Exception:
                continue
        try:
            return frame.locator("body").inner_text(timeout=10_000)
        except Exception:
            return ""

    def capture_evidencia(self, label: str = "emision") -> str:
        return self.capture_evidence("CM10", label)

    def run_single(self, fecha_emision: str | None = None) -> dict:
        fecha = self.configurar_emision(fecha_emision)
        report_path = self.procesar()
        message = self.mensaje_resultado()
        final_path = self.capture_evidencia("emision_final")
        success = bool(report_path) or any(text in message.upper() for text in self.SUCCESS_TEXTS)
        return {
            "success": success,
            "fecha_emision": fecha,
            "message": message,
            "report_screenshot": report_path,
            "final_screenshot": final_path,
        }
