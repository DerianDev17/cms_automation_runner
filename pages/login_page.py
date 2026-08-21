"""
Page Object para la pantalla de inicio de sesión del CMS. Encapsula
la navegación y el formulario de autenticación. Todas las pruebas deben
usar este objeto para ingresar al sistema en lugar de replicar el código
de login en cada test.
"""

from playwright.sync_api import Page, expect

from cms_automation.utils.selectors import (
    HOME_OPTION_INPUT,
    LOGIN_BUTTON,
    LOGIN_MODULE_INPUT,
    LOGIN_OFFICE_INPUT,
    LOGIN_PASS_INPUT,
    LOGIN_USER_INPUT,
)
from cms_automation.utils.exceptions import AuthenticationError


AUTHENTICATION_REJECTION_MESSAGES = (
    "CREDENCIALES INCORRECTAS",
    "HA EXCEDIDO EL NRO. DE INTENTOS FALLIDOS",
    "USUARIO BLOQUEADO",
    "USUARIO INACTIVO",
)


class LoginPage:
    """Modela la pantalla de login del CMS."""

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url.rstrip("/")

    def open(self) -> None:
        """Navega a la ruta de login del CMS."""
        self.page.goto(
            f"{self.base_url}/#/Login",
            wait_until="domcontentloaded",
            timeout=30_000,
        )
        # Esperar a que el campo de usuario sea visible
        expect(self.page.locator(LOGIN_USER_INPUT)).to_be_visible()

    def login(self, username: str, password: str, office: str, module: str | None = None) -> None:
        """Realiza el proceso de autenticación y espera a que cargue el menú principal."""
        __tracebackhide__ = True
        if not office:
            raise ValueError("La oficina es obligatoria para iniciar sesion en el CMS")

        self.page.fill(LOGIN_USER_INPUT, username)
        self.page.fill(LOGIN_PASS_INPUT, password)
        self.page.fill(LOGIN_OFFICE_INPUT, office)
        if module:
            self.page.fill(LOGIN_MODULE_INPUT, module)
        self.page.locator(LOGIN_BUTTON).first.click()
        self.page.wait_for_load_state("networkidle", timeout=15_000)

        home_selector = f"#Sbar, {HOME_OPTION_INPUT}"
        self.page.wait_for_function(
            """
            ({ homeSelector, rejectionMessages }) => {
                const bodyText = (document.body?.innerText || '').toUpperCase();
                return document.querySelector(homeSelector)
                    || rejectionMessages.some(message => bodyText.includes(message));
            }
            """,
            arg={
                "homeSelector": home_selector,
                "rejectionMessages": AUTHENTICATION_REJECTION_MESSAGES,
            },
            timeout=15_000,
        )

        body_text = self.page.locator("body").inner_text().upper()
        rejection = next(
            (message for message in AUTHENTICATION_REJECTION_MESSAGES if message in body_text),
            None,
        )
        if rejection:
            raise AuthenticationError(f"El CMS rechazo el inicio de sesion: {rejection}")

        self.page.wait_for_selector(home_selector, timeout=15_000)
