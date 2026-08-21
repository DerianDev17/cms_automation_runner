import pytest

from cms_automation.pages.cm04_suspension_page import CM04SuspensionPage
from cms_automation.pages.cm06_mantenimiento_page import CM06MantenimientoPage
from cms_automation.pages.cm08_renovacion_page import CM08RenovacionPage
from cms_automation.pages.cm11_cambio_clave_page import CM11CambioClavePage
from cms_automation.pages.cm13_activacion_page import CM13ActivacionPage
from cms_automation.pages.cm63_desbloqueo_page import CM63DesbloqueoPage
from cms_automation.pages.cmc2_reposicion_anuladas_page import CMC2ReposicionAnuladasPage


@pytest.mark.parametrize(
    ("page_class", "module_code"),
    [
        (CM04SuspensionPage, "CM04"),
        (CM06MantenimientoPage, "CM06"),
        (CM08RenovacionPage, "CM08"),
        (CM11CambioClavePage, "CM11"),
        (CM13ActivacionPage, "CM13"),
        (CM63DesbloqueoPage, "CM63"),
        (CMC2ReposicionAnuladasPage, "CMC2"),
    ],
)
def test_page_objects_delegate_evidence_capture(monkeypatch, page_class, module_code):
    page_object = page_class(object())
    calls = []

    def fake_capture(code, label):
        calls.append((code, label))
        return f"evidencias/{code.lower()}/{label}.png"

    monkeypatch.setattr(page_object, "capture_evidence", fake_capture)

    result = page_object.capture_evidencia("resultado")

    assert result == f"evidencias/{module_code.lower()}/resultado.png"
    assert calls == [(module_code, "resultado")]
