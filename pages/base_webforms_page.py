"""
Utilidades base para modulos ASP.NET WebForms embebidos en iframes.
"""

from __future__ import annotations

import csv
import os
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PWTimeout

from cms_automation.utils.evidence import capture_screenshot, timestamped_filename
from cms_automation.utils.selectors import CommonSelectors, get_iframe_selector
from cms_automation.utils.test_data import (
    DataUnavailable,
    discover_select_options,
    get_runtime_cards_csv,
)


class AppErrorDetected(Exception):
    """La pantalla del CMS mostro un error funcional visible."""


class BaseWebFormsPage:
    """Base liviana para Page Objects que trabajan dentro de iframes WebForms."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def load_card_from_runtime(self) -> str:
        """Carga la primera tarjeta disponible en los datos runtime."""
        runtime_csv = get_runtime_cards_csv()
        if not runtime_csv:
            raise DataUnavailable(
                "No se encontraron tarjetas de prueba (TEST_CARDS no definido)"
            )

        with Path(runtime_csv).open(newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            for row in reader:
                card = (row.get("card_number") or "").strip()
                if card:
                    return card

        raise DataUnavailable(
            "El CSV runtime de tarjetas no contiene datos válidos"
        )

    def get_module_frame(
        self,
        module_code: str,
        ready_selector: str | None = None,
        *,
        timeout: int = 30_000,
    ):
        """Espera el iframe del modulo y opcionalmente un control interno."""
        iframe = self.page.wait_for_selector(get_iframe_selector(module_code), timeout=timeout)
        frame = iframe.content_frame()
        if frame is None:
            raise RuntimeError(f"No se pudo obtener el frame de {module_code}")
        if ready_selector:
            (
                frame.locator(ready_selector)
                .filter(visible=True)
                .first
                .wait_for(state="visible", timeout=timeout)
            )
        return frame

    def click_submit(
        self,
        frame,
        *,
        value: str | None = None,
        selector: str | None = None,
        timeout: int = 15_000,
    ) -> None:
        """Hace click en un submit WebForms por selector o por value visible."""
        submit_selector = selector or f"input[type='submit'][value='{value}']"
        control = frame.locator(submit_selector)
        control.wait_for(state="visible", timeout=timeout)
        control.click()

    def wait_for_error_or_ready(
        self,
        frame,
        ready_selector: str,
        *,
        timeout: int = 30_000,
    ) -> None:
        """Espera un estado listo y falla si aparece el banner de error comun."""
        frame.wait_for_selector(ready_selector, timeout=timeout)
        error = frame.locator(CommonSelectors.ERROR_BANNER)
        if error.count() > 0:
            raise AppErrorDetected("El CMS mostro un mensaje de error en pantalla")

    def select_option_with_fallback(
        self,
        frame,
        selectors: list[str],
        label_text: str,
        *,
        module_code: str,
        field_name: str,
    ) -> str | None:
        """Selecciona una opcion WebForms y usa la primera disponible como respaldo."""
        last_options: list[str] = []
        last_selector: str | None = None

        for selector in selectors:
            try:
                if frame.locator(selector).count() == 0:
                    continue
                options = discover_select_options(frame, selector)
            except Exception:
                continue

            last_options = options
            last_selector = selector
            if label_text in options:
                self._select_webforms_option(frame, selector, label_text)
                return label_text

        if last_options and last_selector:
            fallback = last_options[0]
            print(
                f"[{module_code}] {field_name} '{label_text}' no disponible. "
                f"Usando '{fallback}'."
            )
            self._select_webforms_option(frame, last_selector, fallback)
            return fallback

        print(f"[{module_code}] {field_name} sin opciones - saltando.")
        return None

    @staticmethod
    def _select_webforms_option(frame, selector: str, text: str) -> None:
        """Selecciona por texto y dispara el postback esperado por ASP.NET."""
        frame.evaluate(
            """
            ([selector, text]) => {
                const select = document.querySelector(selector);
                if (!select) return;
                const options = Array.from(select.options);
                const match = options.find((option) => option.text.trim().startsWith(text))
                    || options.find((option) => option.text.includes(text));
                if (!match) return;
                select.value = match.value;
                select.dispatchEvent(new Event('change', { bubbles: true }));
                if (typeof __doPostBack === 'function' && select.name) {
                    __doPostBack(select.name, '');
                }
            }
            """,
            [selector, text],
        )
        frame.wait_for_load_state("domcontentloaded", timeout=10_000)
        frame.locator(selector).wait_for(state="visible", timeout=10_000)

    def capture_evidence(self, module_code: str, label: str, *, full_page: bool = True) -> str:
        """Captura evidencia con nombre consistente por modulo."""
        return self.capture_page_evidence(self.page, module_code, label, full_page=full_page)

    def capture_page_evidence(
        self,
        target_page,
        module_code: str,
        label: str,
        *,
        full_page: bool = True,
    ) -> str:
        """Captura evidencia de la pagina indicada con nombre consistente."""
        subdir = None if os.getenv("RUN_ID", "").strip() else module_code.lower()
        filename = timestamped_filename(f"{module_code.lower()}_{label}")
        return capture_screenshot(
            target_page,
            filename,
            full_page=full_page,
            subdir=subdir,
        )

    def click_and_capture_popup(
        self,
        trigger,
        module_code: str,
        label: str,
        *,
        timeout: int = 15_000,
        optional: bool = True,
        close_popup: bool = True,
    ) -> str | None:
        """Hace click y captura el popup de reporte si se abre."""
        try:
            with self.page.expect_popup(timeout=timeout) as popup_info:
                trigger.click()
        except PWTimeout:
            if optional:
                return None
            raise

        popup = popup_info.value
        try:
            popup.wait_for_load_state("load", timeout=timeout)
            popup.locator("body").wait_for(state="visible", timeout=timeout)
            return self.capture_page_evidence(popup, module_code, label)
        finally:
            if close_popup:
                try:
                    popup.close()
                except Exception:
                    pass
            try:
                self.page.bring_to_front()
            except Exception:
                pass
