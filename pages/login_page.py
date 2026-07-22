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
        if not office:
            raise ValueError("La oficina es obligatoria para iniciar sesion en el CMS")

        self.page.fill(LOGIN_USER_INPUT, username)
        self.page.fill(LOGIN_PASS_INPUT, password)
        self.page.fill(LOGIN_OFFICE_INPUT, office)
        if module:
            self.page.fill(LOGIN_MODULE_INPUT, module)
        self.page.locator(LOGIN_BUTTON).first.click()
        self.page.wait_for_load_state("networkidle", timeout=15_000)
        self.page.wait_for_selector(f"#Sbar, {HOME_OPTION_INPUT}", timeout=15_000)
