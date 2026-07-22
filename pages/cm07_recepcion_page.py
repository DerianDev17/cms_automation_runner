"""
Page Object para el modulo CM07 - Recepcion de Tarjetas.
"""
from __future__ import annotations

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError
from utils.test_data import DataUnavailable


class CM07RecepcionPage(BaseWebFormsPage):
    """Modela la pantalla CM07 - Recepcion de Tarjetas."""

    MODULE_CODE = "CM07"
    LOT_SELECTORS = [
        "#ctl00_maincontent_CboLote",
        "#ctl00_maincontent_CboLotes",
        "#ctl00_maincontent_CboNroLote",
        "#ctl00_maincontent_CboLoteRecibir",
        "select[id*='Lote']",
    ]
    PROCESS_BUTTON_SELECTORS = [
        "#ctl00_maincontent_BtnProcesar",
        "#ctl00_maincontent_BtnRecibir",
        "#ctl00_maincontent_BtnContinuar",
        "#ctl00_maincontent_BtnAceptar",
        "input[type='submit'][value='Procesar']",
        "input[type='submit'][value='Continuar']",
        "input[type='submit'][value='Aceptar']",
    ]

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm07()

    def _get_frame(self):
        return self.get_module_frame("CM07", "body")

    def seleccionar_lote_pendiente(self) -> str:
        frame = self._get_frame()
        for selector in self.LOT_SELECTORS:
            combo = frame.locator(selector).first
            try:
                if combo.count() == 0 or not combo.is_visible():
                    continue
                combo.wait_for(state="visible", timeout=10_000)
                options = combo.locator("option")
                for index in range(options.count()):
                    option = options.nth(index)
                    label = option.inner_text().strip()
                    value = option.get_attribute("value") or ""
                    if not label or "seleccione" in label.lower():
                        continue
                    combo.select_option(index=index)
                    frame.wait_for_timeout(800)
                    return label or value
            except Exception:
                continue
        raise DataUnavailable("CM07 no tiene lotes pendientes disponibles para recepcion")

    def procesar_recepcion(self) -> str | None:
        frame = self._get_frame()
        for selector in self.PROCESS_BUTTON_SELECTORS:
            btn = frame.locator(selector).first
            try:
                if btn.count() == 0 or not btn.is_visible():
                    continue
                btn.wait_for(state="visible", timeout=15_000)
                return self.click_and_capture_popup(
                    btn,
                    "CM07",
                    "tarjetas_recibidas",
                    timeout=20_000,
                )
            except Exception:
                continue
        raise ElementNotFoundError("CM07 no encontro boton para procesar la recepcion")

    def capture_evidencia(self, label: str = "recepcion") -> str:
        return self.capture_evidence("CM07", label)

    def run_single(self) -> dict:
        lote = self.seleccionar_lote_pendiente()
        report_path = self.procesar_recepcion()
        final_path = self.capture_evidencia("recepcion_final")
        return {
            "success": bool(report_path or final_path),
            "lote": lote,
            "report_screenshot": report_path,
            "final_screenshot": final_path,
        }
