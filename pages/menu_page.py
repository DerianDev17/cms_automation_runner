"""
Page Object para la navegación por el menú principal del CMS. Contiene
métodos para abrir cada módulo (CM) desde la vista de menú. Las rutas y
selectores utilizados aquí deben ser actualizados de acuerdo con los
data‑testids o textos visibles en la aplicación. Centralizar la
navegación evita duplicar la lógica de localización de elementos.
"""

import re

from playwright.sync_api import Page, TimeoutError as PWTimeout


MODULE_CODE_PATTERN = re.compile(r"(?:CM[A-Z0-9]{2}|WS\d{2}|MD\d{2})")


class MenuPage:
    """Modela la navegación del menú principal del CMS."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def open_module(self, module_code: str) -> None:
        """Abre cualquier modulo soportado usando un codigo CMS validado."""
        normalized_code = (module_code or "").strip().upper()
        if not MODULE_CODE_PATTERN.fullmatch(normalized_code):
            raise ValueError(f"Codigo de modulo invalido: {module_code!r}")
        self._open_menu_item(normalized_code)

    def _open_menu_item(self, text: str) -> None:
        """
        Método genérico para abrir un elemento del menú usando el cuadro de búsqueda.
        Llena el input de búsqueda (por id), hace clic en el botón de buscar y espera el iframe del módulo.
        """
        iframe_selector = f"iframe[name='iframe_{text.upper()}']"
        for attempt in range(2):
            self.page.fill("#Sbar", text)
            self.page.click("button.searchB", force=True)
            try:
                self.page.wait_for_selector(iframe_selector, timeout=15_000)
                return
            except PWTimeout:
                if attempt == 1:
                    raise

    def open_cm01(self) -> None:
        """Abre el módulo CM01 – Solicitud de Tarjetas Nominadas."""
        self._open_menu_item("CM01")

    def open_cm02(self) -> None:
        """Abre el módulo CM02 – Solicitud Tarjeta Adicional."""
        self._open_menu_item("CM02")

    def open_cm03(self) -> None:
        """Abre el módulo CM03 – Entrega de Tarjetas."""
        self._open_menu_item("CM03")

    def open_cm04(self) -> None:
        """Abre el módulo CM04 – Suspensión / Reposición de Tarjetas."""
        self._open_menu_item("CM04")

    def open_cm06(self) -> None:
        """Abre el módulo CM06 – Mantenimiento de Tarjetas."""
        self._open_menu_item("CM06")

    def open_cm08(self) -> None:
        """Abre el módulo CM08 – Renovación por Vigencia."""
        self._open_menu_item("CM08")

    def open_cm07(self) -> None:
        """Abre el módulo CM07 – Recepción de Tarjetas."""
        self._open_menu_item("CM07")

    def open_cm10(self) -> None:
        """Abre el módulo CM10 – Emisión de Tarjetas."""
        self._open_menu_item("CM10")

    def open_cm11(self) -> None:
        """Abre el módulo CM11 – Cambio de Clave."""
        self._open_menu_item("CM11")

    def open_cm13(self) -> None:
        """Abre el módulo CM13 – Activación de Tarjetas."""
        self._open_menu_item("CM13")

    def open_cm14(self) -> None:
        """Abre el módulo CM14 – Trazabilidad de Tarjetas."""
        self._open_menu_item("CM14")

    def open_cm44(self) -> None:
        """Abre el módulo CM44 – Reimpresión de Solicitudes."""
        self._open_menu_item("CM44")

    def open_cm45(self) -> None:
        """Abre el módulo CM45 – Consulta de Tarjetas."""
        self._open_menu_item("CM45")

    def open_cm16(self) -> None:
        """Abre el módulo CM16 – Tarjeta por Cuenta."""
        self._open_menu_item("CM16")

    def open_cm18(self) -> None:
        """Abre el módulo CM18 – Tarjetas por Opción."""
        self._open_menu_item("CM18")

    def open_cm19(self) -> None:
        """Abre el módulo CM19 – Historial de Tarjetas."""
        self._open_menu_item("CM19")

    def open_cm21(self) -> None:
        """Abre el módulo CM21 – Consulta de Clave."""
        self._open_menu_item("CM21")

    def open_cm22(self) -> None:
        """Abre el módulo CM22 – Reporte de Tarjetas por Procesos."""
        self._open_menu_item("CM22")

    def open_cm46(self) -> None:
        """Abre el módulo CM46 – Reporte de Lotes Pendientes."""
        self._open_menu_item("CM46")

    def open_cm60(self) -> None:
        """Abre el módulo CM60 – Tarjetas Canceladas."""
        self._open_menu_item("CM60")

    def open_cm63(self) -> None:
        """Abre el módulo CM63 – Desbloqueo de Tarjetas."""
        self._open_menu_item("CM63")

    def open_cmc2(self) -> None:
        """Abre el módulo CMC2 – Reposición Tarjetas Anuladas."""
        self._open_menu_item("CMC2")

    def open_cm85(self) -> None:
        """Abre el módulo CM85 – Reporte de Tarjetas Emitidas."""
        self._open_menu_item("CM85")

    def open_cm83(self) -> None:
        """Abre el módulo CM83 – Cupos por Oficina."""
        self._open_menu_item("CM83")

    def open_cm70(self) -> None:
        """Abre el módulo CM70 – Solicitud Tarjetas Innominadas."""
        self._open_menu_item("CM70")

    def open_cmb7(self) -> None:
        """Abre el módulo CMB7 – Tarjeta Adicional Innominada."""
        self._open_menu_item("CMB7")

    def open_cm86(self) -> None:
        """Abre el módulo CM86 – Impresión Tarjetas Innominadas."""
        self._open_menu_item("CM86")

    # Métodos para módulos de switch (WS)
    def open_ws01(self) -> None:
        """Abre el módulo WS01 – Movimientos del Switch."""
        self._open_menu_item("WS01")

    def open_ws02(self) -> None:
        """Abre el módulo WS02 – Consulta de Transacciones Switch."""
        self._open_menu_item("WS02")

    def open_cm87(self) -> None:
        """Abre el módulo CM87 – Historia de Tarjetas por Oficina."""
        self._open_menu_item("CM87")

    def open_cma4(self) -> None:
        """Abre el módulo CMA4 – Tarjetas Emitidas por Producto."""
        self._open_menu_item("CMA4")

    def open_cm88(self) -> None:
        """Abre el módulo CM88 – Tarjetas Anuladas/Suspendidas."""
        self._open_menu_item("CM88")

    def open_cm17(self) -> None:
        """Abre el módulo CM17 – Reporte de Costos."""
        self._open_menu_item("CM17")

    def open_cm89(self) -> None:
        """Abre el módulo CM89 – Tarjetas por Vencer."""
        self._open_menu_item("CM89")

    def open_cm97(self) -> None:
        """Abre el módulo CM97 – Tarjetas por BIN."""
        self._open_menu_item("CM97")

    def open_md16(self) -> None:
        """Abre el módulo MD16 – Autorización de Transacciones."""
        self._open_menu_item("MD16")
