import pytest

from cms_automation.pages.cm17_costos_page import CM17CostosPage
from cms_automation.pages.cm88_anuladas_suspendidas_page import CM88AnuladasSuspendidasPage
from cms_automation.pages.cm89_vencer_page import CM89VencerPage
from cms_automation.pages.cm97_bin_page import CM97BinPage
from cms_automation.pages.cma4_emitidas_producto_page import CMA4EmitidasProductoPage
from cms_automation.pages.md16_autorizaciones_page import MD16AutorizacionesPage


@pytest.mark.parametrize(
    ("page_class", "module_code", "expected_calls"),
    [
        (CM17CostosPage, "CM17", 4),
        (CM88AnuladasSuspendidasPage, "CM88", 3),
        (CM89VencerPage, "CM89", 3),
        (CM97BinPage, "CM97", 3),
        (CMA4EmitidasProductoPage, "CMA4", 5),
        (MD16AutorizacionesPage, "MD16", 2),
    ],
)
def test_report_filters_delegate_to_shared_webforms_helper(
    monkeypatch,
    page_class,
    module_code,
    expected_calls,
):
    page_object = page_class(object())
    frame = object()
    calls = []

    monkeypatch.setattr(page_object, "_get_frame", lambda: frame)

    def fake_select(actual_frame, selectors, label, **metadata):
        calls.append((actual_frame, selectors, label, metadata))
        return label

    monkeypatch.setattr(page_object, "select_option_with_fallback", fake_select)

    page_object.set_filters()

    assert len(calls) == expected_calls
    assert all(call[0] is frame for call in calls)
    assert all(call[3]["module_code"] == module_code for call in calls)
