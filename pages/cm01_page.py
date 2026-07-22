# pages/cm01_page.py
from playwright.sync_api import Page, FrameLocator, Locator, TimeoutError as PWTimeout
import time
from pathlib import Path
from datetime import datetime
from utils.test_data import get_runtime_clients, DataUnavailable


class CM01Page:
    MODAL_IFRAME_NAME = "iframe_CM01"

    # --- DETALLE (arriba) ---
    SEL_NOMBRE        = "xpath=//*[@id='ctl00_maincontent_TxtNombre']"
    SEL_DIRECCION     = "xpath=//*[@id='ctl00_maincontent_CboDirecciones']"
    SEL_TELEFONO      = "xpath=//*[@id='ctl00_maincontent_TxtTelefono']"
    SEL_BIN           = "xpath=//*[@id='ctl00_maincontent_CboBines']"
    SEL_NUMERO_TAR    = "xpath=//*[@id='ctl00_maincontent_CboNumeroTar']"
    SEL_GRUPO         = "xpath=//*[@id='ctl00_maincontent_CboGrupo']"

    GRID              = "xpath=//*[@id='ctl00_maincontent_XGrid1']"
    GRID_ROWS         = "xpath=//*[@id='ctl00_maincontent_XGrid1']//tr[td]"
    COMBO_BUSCAR_POR  = "#ctl00_maincontent_CboTipoDato"
    IN_APELLIDOS      = "#ctl00_maincontent_TxtDatoCliente"
    IN_NOMBRES        = "#ctl00_maincontent_TxtNombres"
    BTN_CONSULTAR     = "#ctl00_maincontent_BtnConsultar"

    # --- GENERALES (abajo, pestaña) ---
    GEN_CUENTAS       = "xpath=//*[@id='ctl00_maincontent_TabGeneral_TPanel1_CboCuentas']"
    GEN_APELLIDO      = "xpath=//*[@id='ctl00_maincontent_TabGeneral_TPanel1_TxtApellido']"
    GEN_TIPO_CLIENTE  = "xpath=//*[@id='ctl00_maincontent_TabGeneral_TPanel1_CboTipoCliente']"
    GEN_MODELO        = "xpath=//*[@id='ctl00_maincontent_TabGeneral_TPanel1_CboModelo']"
    GEN_MAX_MOV       = "xpath=//*[@id='ctl00_maincontent_TabGeneral_TPanel1_TxtMaxMovimientos']"
    GEN_FINALIZAR     = "xpath=//*[@id='ctl00_maincontent_TabGeneral_TPanel1_BtnFinalizar']"

    # Mensajes frecuentes
    ERROR_LOCATORS = [
        "text=EL TIPO DE IDENTIFICACION INGRESADA NO CORRESPONDE A LA PERSONA",
        "text=CUENTA NO EXISTE",
        "text=maximum message size quota",
        "text=MaxReceivedMessageSize",
        "text=Datos no disponibles",
        "text=Error en petición al Core",
    ]
    MSG_TIENE_TARJETA = "text=Ya tiene tarjeta principal"

    def __init__(self, page: Page) -> None:
        self.page = page
        self.frame: FrameLocator | None = None

    # ---------- Apertura del módulo ----------
    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm01()
        self.page.wait_for_selector(f"iframe[name^='{self.MODAL_IFRAME_NAME}']", timeout=20_000)
        self.frame = self.page.frame_locator(f"iframe[name^='{self.MODAL_IFRAME_NAME}']")

    def open(self) -> None:
        self.page.wait_for_selector("input[placeholder='Opción']", timeout=15_000)
        self.page.fill("input[placeholder='Opción']", "CM01")
        # Si no existe el botón searchB en tu build, usamos Enter como fallback
        try:
            self.page.click("button.searchB", force=True)
        except Exception:
            self.page.keyboard.press("Enter")

        # <-- Cambia a starts-with por si el name del iframe tiene sufijo dinámico
        self.page.wait_for_selector(f"iframe[name^='{self.MODAL_IFRAME_NAME}']", timeout=20_000)
        self.frame = self.page.frame_locator(f"iframe[name^='{self.MODAL_IFRAME_NAME}']")

        try:
            self.frame.locator("text=CM01 Solicitud de Tarjetas").first.wait_for(timeout=8_000)
        except PWTimeout:
            pass


    # ---------- util: esperar el overlay "Procesando..." ----------
    def _wait_processing(self, total_timeout_ms: int = 15_000) -> None:
        overlay = self.frame.locator("text=Procesando, Por favor espere")
        try:
            if overlay.is_visible():
                overlay.wait_for(state="hidden", timeout=total_timeout_ms)
        except PWTimeout:
            pass

    # ---------- Buscar por ----------
    @property
    def buscar_por_combo(self) -> Locator:
        return self.frame.locator(self.COMBO_BUSCAR_POR)

    def select_buscar_por(self, label: str = "Consulta Por Nombre") -> None:
        self.buscar_por_combo.wait_for(state="visible", timeout=15_000)
        opciones = self.buscar_por_combo.inner_text()
        assert label in opciones, f"'Buscar por' no tiene la opción: {label}. Opciones: {opciones}"
        self.buscar_por_combo.select_option(label=label)
        self._wait_processing()

    # ---------- Consulta por nombre ----------
    def consultar_por_nombre(self, apellidos: str, nombres: str) -> None:
        self.frame.locator(self.IN_APELLIDOS).wait_for(state="visible", timeout=10_000)
        self.frame.locator(self.IN_NOMBRES).wait_for(state="visible", timeout=10_000)
        self.frame.locator(self.IN_APELLIDOS).fill(apellidos)
        self.frame.locator(self.IN_NOMBRES).fill(nombres)
        self.frame.locator(self.BTN_CONSULTAR).click()
        self._wait_processing()
        self.frame.locator(self.GRID_ROWS).first.wait_for(state="visible", timeout=15_000)

    def _get_row_safely(self, index: int, timeout_ms: int = 30_000) -> Locator | None:
        """
        Revalida que la fila index exista y esté visible (evita el timeout al scrollear).
        """
        rows = self.frame.locator(self.GRID_ROWS)
        deadline = time.time() + (timeout_ms / 1000)
        while time.time() < deadline:
            try:
                if rows.count() > index:
                    row = rows.nth(index)
                    row.wait_for(state="visible", timeout=2_000)
                    return row
            except Exception:
                pass
            self.page.wait_for_timeout(200)
        return None

    def _marcar_primeros_n_checks(self, fila: Locator, n: int = 3) -> int:
        """
        Marca los primeros N checkboxes habilitados de la fila (simple y directo).
        Devuelve cuántos logró marcar.
        """
        chks = fila.locator("input[type='checkbox']:not([disabled])")
        total = chks.count()
        marcados = 0
        for i in range(min(n, total)):
            cb = chks.nth(i)
            try:
                if not cb.is_checked():
                    cb.check(force=True)
            except Exception:
                try:
                    cb.click(force=True)
                except Exception:
                    continue
            marcados += 1
        return marcados

    # ==================== Selección fila + checks + continuar ====================
    def seleccionar_y_continuar_hasta_generales(self, max_filas: int | None = None) -> bool:
        rows = self.frame.locator(self.GRID_ROWS)
        total = rows.count()
        if total == 0:
            return False
        if max_filas is not None:
            total = min(total, max_filas)

        for i in range(total):
            # 1) Tomar la fila i de forma segura (evita scroll a elementos "detached")
            fila = self._get_row_safely(i)
            if not fila:
                continue

            # 2) Abrir detalle con doble click (fallback click+Enter)
            celda0 = fila.locator("td").first
            try:
                celda0.scroll_into_view_if_needed()
                celda0.dblclick(timeout=4_000)
            except Exception:
                try:
                    celda0.click()
                    celda0.press("Enter")
                except Exception:
                    continue
            self._wait_processing()

            # 3) Si hay mensaje de error, descarta y prueba otra fila
            if self._hay_mensaje_error_visible(timeout_ms=900):
                self._descartar_modal_con_escape(celda0)
                continue

            # 4) Verifica que el detalle esté visible
            if not self._detalle_visible(timeout_ms=3_000):
                continue

            # 5) Marca TRES checks (simple, sin headers)
            marcados = self._marcar_primeros_n_checks(fila, n=3)

            # 6) Continuar
            try:
                self.frame.get_by_role("button", name="Continuar").click()
            except Exception:
                self.frame.locator("#ctl00_maincontent_BtnContinuar").click()
            self._wait_processing()

            # 7) Si sale "Ya tiene tarjeta…", cierra y prueba con otra fila
            if self._mensaje_tiene_tarjeta():
                try:
                    self.frame.locator("body").press("Escape")
                except Exception:
                    pass
                continue

            # 8) Llegaste a GENERALES
            if self._generales_visible(timeout_ms=6_000):
                return True

        return False


    # ==================== Checks + continuar (sin headers) ====================
    def _first_enabled_checkbox(self, scope: Locator) -> Locator | None:
        """
        Retorna el primer checkbox visible y NO deshabilitado dentro del 'scope'.
        """
        chks = scope.locator("input[type='checkbox']")
        n = chks.count()
        for i in range(n):
            c = chks.nth(i)
            try:
                c.first.wait_for(state="visible", timeout=1500)
                if not c.is_disabled():
                    return c
            except Exception:
                continue
        return None

    def _marcar_cuenta_y_continuar_y_validar_generales_sin_headers(self, fila: Locator) -> bool:
        """
        Hace: Edit -> marcar un checkbox habilitado (asumimos 'Redes') -> Update ->
              marcar checkbox de selección (primer habilitado) -> Continuar.
        Si sale 'Ya tiene tarjeta principal', retorna False.
        Si cargan selectores de Generales, retorna True.
        """
        # 1) Edit
        self.frame.get_by_text("Edit", exact=True).first.click()
        self._wait_processing()

        # 2) 'Redes' = primer checkbox habilitado de la fila
        fila_ref = self._selected_or_first_row()
        chk_redes = self._first_enabled_checkbox(fila_ref)  # primer habilitado
        if chk_redes is None:
            # fallback: buscar en toda la fila cualquier checkbox visible
            chks_row = fila_ref.locator("input[type='checkbox']")
            if chks_row.count() > 0:
                chk_redes = chks_row.first
        if chk_redes:
            try:
                if not chk_redes.is_checked():
                    chk_redes.check(force=True)
            except Exception:
                try:
                    chk_redes.click(force=True)
                except Exception:
                    # último recurso: click al td contenedor
                    chk_redes.evaluate("el => el.parentElement.click()")
        # no forzamos assert aquí: algunos skins no reportan checked

        # 3) Update
        self.frame.get_by_text("Update", exact=True).first.click()
        self._wait_processing()

        # 4) Check de selección = primer checkbox habilitado (re-localizar fila)
        fila_ref = self._selected_or_first_row()
        chk_sel = self._first_enabled_checkbox(fila_ref)
        if chk_sel is None:
            # fallback: primer checkbox visible en la fila
            chks_row = fila_ref.locator("input[type='checkbox']")
            if chks_row.count() > 0:
                chk_sel = chks_row.first

        if chk_sel:
            try:
                if not chk_sel.is_checked():
                    chk_sel.check(force=True)
            except Exception:
                try:
                    chk_sel.click(force=True)
                except Exception:
                    try:
                        chk_sel.evaluate("el => el.parentElement.click()")
                    except Exception:
                        pass

        # 5) Continuar
        try:
            self.frame.get_by_role("button", name="Continuar").click()
        except Exception:
            self.frame.locator("#ctl00_maincontent_BtnContinuar").click()
        self._wait_processing()

        # 6) Mensaje rojo 'Ya tiene tarjeta principal'
        if self._mensaje_tiene_tarjeta():
            try:
                self.frame.locator("body").press("Escape")
            except Exception:
                pass
            return False

        # 7) Validar GENERALES
        return self._generales_visible(timeout_ms=6_000)

    # ==================== Utilidades de fila ====================
    def _selected_or_first_row(self) -> Locator:
        sel = self.frame.locator(f"{self.GRID}//tr[contains(@class,'Selected') or @aria-selected='true']")
        if sel.count() > 0:
            return sel.first
        return self.frame.locator(f"{self.GRID}//tr[td]").first

    # ==================== Detectores / validadores ====================
    def _hay_mensaje_error_visible(self, timeout_ms: int = 800) -> bool:
        for sel in self.ERROR_LOCATORS:
            try:
                loc = self.frame.locator(sel).first
                if loc.is_visible():
                    return True
                loc.wait_for(state="visible", timeout=timeout_ms)
                return True
            except Exception:
                continue
        return False

    def _mensaje_tiene_tarjeta(self) -> bool:
        try:
            loc = self.frame.locator(self.MSG_TIENE_TARJETA).first
            if loc.is_visible():
                return True
            loc.wait_for(state="visible", timeout=800)
            return True
        except Exception:
            return False

    def _detalle_visible(self, timeout_ms: int = 3_000) -> bool:
        required = [
            self.SEL_NOMBRE, self.SEL_DIRECCION, self.SEL_TELEFONO,
            self.SEL_BIN, self.SEL_NUMERO_TAR, self.SEL_GRUPO
        ]
        try:
            for sel in required:
                self.frame.locator(sel).first.wait_for(state="visible", timeout=timeout_ms)
            return True
        except Exception:
            return False

    def _generales_visible(self, timeout_ms: int = 6_000) -> bool:
        required = [
            self.GEN_CUENTAS, self.GEN_APELLIDO, self.GEN_TIPO_CLIENTE,
            self.GEN_MODELO, self.GEN_MAX_MOV, self.GEN_FINALIZAR
        ]
        try:
            for sel in required:
                self.frame.locator(sel).first.wait_for(state="visible", timeout=timeout_ms)
            return True
        except Exception:
            return False

    def _descartar_modal_con_escape(self, any_element: Locator) -> None:
        try:
            any_element.press("Escape")
        except Exception:
            pass

    # ==================== Run single desde datos runtime ====================
    def capture_evidencia(self, label: str = "solicitud") -> str:
        evidence_dir = Path(__file__).resolve().parent.parent / "evidencias" / "cm01"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = evidence_dir / f"cm01_{label}_{timestamp}.png"
        self.page.screenshot(path=str(path), full_page=True)
        return str(path)

    def _run_single_legacy(self) -> None:
        clients = get_runtime_clients()
        if not clients:
            raise DataUnavailable("No hay clientes definidos en TEST_CLIENTS para CM01")

        cliente = clients[0].strip()
        if "," in cliente:
            partes = [p.strip() for p in cliente.split(",", 1)]
            apellidos = partes[0]
            nombres = partes[1] if len(partes) > 1 else ""
        else:
            apellidos = cliente
            nombres = ""

        self.open()
        self.select_buscar_por("Consulta Por Nombre")
        self.consultar_por_nombre(apellidos, nombres)
        if not self.seleccionar_y_continuar_hasta_generales():
            raise DataUnavailable(
                "CM01: No se pudo llegar a la pestaña Generales con el cliente proporcionado. "
                "Verifique que el cliente no tenga ya una tarjeta principal."
            )
        self.capture_evidencia("generales")

    @staticmethod
    def _parse_candidate(cliente: str) -> dict[str, str]:
        cliente = (cliente or "").strip()
        if "|" in cliente:
            partes = [p.strip() for p in cliente.split("|", 1)]
            return {"apellidos": partes[0], "nombres": partes[1] if len(partes) > 1 else ""}
        if "," in cliente:
            partes = [p.strip() for p in cliente.split(",", 1)]
            return {"apellidos": partes[0], "nombres": partes[1] if len(partes) > 1 else ""}
        return {"apellidos": cliente, "nombres": ""}

    def run_discovery(
        self,
        clients: list[str] | None = None,
        *,
        max_filas: int | None = None,
    ) -> dict:
        clients = clients if clients is not None else get_runtime_clients()
        if not clients:
            raise DataUnavailable("No hay clientes definidos en TEST_CLIENTS para CM01")

        if self.frame is None:
            self.open()
        self.select_buscar_por("Consulta Por Nombre")

        attempts = []
        for cliente in clients:
            candidate = self._parse_candidate(cliente)
            if not candidate["apellidos"] and not candidate["nombres"]:
                continue

            try:
                self.consultar_por_nombre(candidate["apellidos"], candidate["nombres"])
                success = self.seleccionar_y_continuar_hasta_generales(max_filas=max_filas)
            except Exception as exc:
                attempts.append({
                    "candidate": candidate,
                    "success": False,
                    "error": str(exc),
                })
                continue

            attempts.append({"candidate": candidate, "success": success})
            if success:
                evidence = self.capture_evidencia("generales")
                return {
                    "success": True,
                    "mode": "discovery",
                    "candidate": candidate,
                    "attempts": attempts,
                    "evidence": evidence,
                }

        return {
            "success": False,
            "mode": "discovery",
            "reason": "CM01: No se pudo llegar a la pestaña Generales con los clientes proporcionados.",
            "attempts": attempts,
        }

    def run_single(self) -> dict:
        return self.run_discovery()
