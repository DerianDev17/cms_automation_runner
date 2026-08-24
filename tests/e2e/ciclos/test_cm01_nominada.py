from pathlib import Path

import pytest

from cms_automation.pages.ciclos.ciclo_tarjeta import cm01_solicitud_tarjeta_nominada


pytestmark = pytest.mark.cm01


def test_cm01_nominada(page, login):
    login()

    # Ejecutar CM01 (fase que implementamos en el stub)
    cm01_solicitud_tarjeta_nominada(page)

    # Evidencia
    Path("screenshots").mkdir(exist_ok=True)
    page.screenshot(path="screenshots/cm01_generales_autorizaciones.png", full_page=True)
