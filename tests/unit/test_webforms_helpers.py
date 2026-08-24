from pathlib import Path

import pytest
from playwright.sync_api import TimeoutError as PWTimeout

from cms_automation.pages import base_webforms_page
from cms_automation.pages.base_webforms_page import BaseWebFormsPage
from cms_automation.utils.selectors import CommonSelectors
from cms_automation.utils.test_data import DataUnavailable


class _FakeLocator:
    def __init__(self, selector, calls):
        self.selector = selector
        self.calls = calls

    def click(self):
        self.calls.append(("click", self.selector))

    def wait_for(self, state, timeout):
        self.calls.append(("wait_for", self.selector, state, timeout))

    def filter(self, *, visible):
        self.calls.append(("filter", self.selector, visible))
        return self

    @property
    def first(self):
        self.calls.append(("first", self.selector))
        return self

    def count(self):
        return 0


class _FakeFrame:
    def __init__(self, calls):
        self.calls = calls

    def wait_for_selector(self, selector, timeout):
        self.calls.append(("frame_wait_for_selector", selector, timeout))

    def locator(self, selector):
        self.calls.append(("frame_locator", selector))
        return _FakeLocator(selector, self.calls)


class _FakeIframe:
    def __init__(self, frame):
        self._frame = frame

    def content_frame(self):
        return self._frame


class _FakePage:
    def __init__(self):
        self.calls = []
        self.frame = _FakeFrame(self.calls)

    def wait_for_selector(self, selector, timeout):
        self.calls.append(("page_wait_for_selector", selector, timeout))
        return _FakeIframe(self.frame)

    def screenshot(self, path, full_page):
        Path(path).write_bytes(b"fake")


class _FakePopup:
    def __init__(self, calls, *, load_timeout=False):
        self.calls = calls
        self.load_timeout = load_timeout

    def wait_for_load_state(self, state, timeout):
        self.calls.append(("popup_wait_for_load_state", state, timeout))
        if self.load_timeout:
            raise PWTimeout("popup no cargado")

    def locator(self, selector):
        self.calls.append(("popup_locator", selector))
        return _FakeLocator(selector, self.calls)

    def wait_for_timeout(self, timeout):
        self.calls.append(("popup_wait_for_timeout", timeout))

    def screenshot(self, path, full_page):
        self.calls.append(("popup_screenshot", path, full_page))
        Path(path).write_bytes(b"popup")

    def close(self):
        self.calls.append(("popup_close",))


class _PopupInfo:
    def __init__(self, popup):
        self.value = popup


class _ExpectPopup:
    def __init__(self, calls, *, raise_timeout=False, popup_load_timeout=False):
        self.calls = calls
        self.raise_timeout = raise_timeout
        self.popup = _FakePopup(calls, load_timeout=popup_load_timeout)
        self.info = _PopupInfo(self.popup)

    def __enter__(self):
        self.calls.append(("expect_popup_enter",))
        return self.info

    def __exit__(self, exc_type, exc, tb):
        self.calls.append(("expect_popup_exit",))
        if self.raise_timeout:
            raise PWTimeout("no popup")
        return False


class _FakePageWithPopup(_FakePage):
    def __init__(self, *, raise_timeout=False, popup_load_timeout=False):
        super().__init__()
        self.raise_timeout = raise_timeout
        self.popup_load_timeout = popup_load_timeout

    def expect_popup(self, timeout):
        self.calls.append(("expect_popup", timeout))
        return _ExpectPopup(
            self.calls,
            raise_timeout=self.raise_timeout,
            popup_load_timeout=self.popup_load_timeout,
        )

    def bring_to_front(self):
        self.calls.append(("bring_to_front",))


class _FakeClickTarget:
    def __init__(self, calls):
        self.calls = calls

    def click(self):
        self.calls.append(("target_click",))


class _FakeSelectLocator:
    def __init__(self, selector, options_by_selector, calls, disabled_selectors):
        self.selector = selector
        self.options_by_selector = options_by_selector
        self.calls = calls
        self.disabled_selectors = disabled_selectors

    def count(self):
        base_selector = self.selector.removesuffix(" option")
        return int(base_selector in self.options_by_selector)

    def all_text_contents(self):
        base_selector = self.selector.removesuffix(" option")
        return self.options_by_selector.get(base_selector, [])

    def is_enabled(self):
        return self.selector not in self.disabled_selectors

    def wait_for(self, state, timeout):
        self.calls.append(("select_wait_for", self.selector, state, timeout))

    def select_option(self, *, index):
        self.calls.append(("select_option", self.selector, index))


class _FakeSelectFrame:
    def __init__(self, options_by_selector, *, timeout=False, disabled_selectors=None):
        self.options_by_selector = options_by_selector
        self.timeout = timeout
        self.disabled_selectors = set(disabled_selectors or [])
        self.calls = []

    def locator(self, selector):
        return _FakeSelectLocator(
            selector,
            self.options_by_selector,
            self.calls,
            self.disabled_selectors,
        )

    def wait_for_load_state(self, state, timeout):
        self.calls.append(("wait_for_load_state", state, timeout))
        if self.timeout:
            raise PWTimeout("timeout")

    def wait_for_timeout(self, timeout):
        self.calls.append(("wait_for_timeout", timeout))


def test_get_module_frame_waits_for_iframe_and_ready_selector():
    page = _FakePage()
    helper = BaseWebFormsPage(page)

    frame = helper.get_module_frame("WS02", "#ctl00_maincontent_BtnConsultar")

    assert frame is page.frame
    assert ("page_wait_for_selector", "iframe[name='iframe_WS02']", 30_000) in page.calls
    assert ("filter", "#ctl00_maincontent_BtnConsultar", True) in page.calls
    assert ("first", "#ctl00_maincontent_BtnConsultar") in page.calls
    assert (
        "wait_for",
        "#ctl00_maincontent_BtnConsultar",
        "visible",
        30_000,
    ) in page.calls


def test_get_module_frame_filters_visible_controls_before_choosing_first():
    page = _FakePage()
    helper = BaseWebFormsPage(page)
    selector = "select, input[type='text'], input[type='number']"

    helper.get_module_frame("CM35", selector)

    filter_index = page.calls.index(("filter", selector, True))
    first_index = page.calls.index(("first", selector))
    wait_index = page.calls.index(("wait_for", selector, "visible", 30_000))
    assert filter_index < first_index < wait_index


def test_load_card_from_runtime_returns_first_available_card(monkeypatch, tmp_path):
    runtime_csv = tmp_path / "cards.csv"
    runtime_csv.write_text(
        "card_number\n\n1234567890123456\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(
        base_webforms_page,
        "get_runtime_cards_csv",
        lambda: str(runtime_csv),
    )

    card = BaseWebFormsPage(_FakePage()).load_card_from_runtime()

    assert card == "1234567890123456"


def test_load_card_from_runtime_rejects_missing_runtime_data(monkeypatch):
    monkeypatch.setattr(base_webforms_page, "get_runtime_cards_csv", lambda: None)

    with pytest.raises(DataUnavailable, match="TEST_CARDS no definido"):
        BaseWebFormsPage(_FakePage()).load_card_from_runtime()


def test_click_submit_uses_webforms_submit_selector_by_value():
    page = _FakePage()
    helper = BaseWebFormsPage(page)
    frame = page.frame

    helper.click_submit(frame, value="Consultar")

    assert ("frame_locator", "input[type='submit'][value='Consultar']") in page.calls
    assert ("click", "input[type='submit'][value='Consultar']") in page.calls


def test_common_selectors_include_webforms_submit_controls():
    assert "#ctl00_maincontent_BtnConsultar" in CommonSelectors.BTN_CONSULTAR
    assert "input[type='submit'][value='Aceptar']" == CommonSelectors.INPUT_SUBMIT_ACEPTAR
    assert "Ha ocurrido un error" in CommonSelectors.ERROR_BANNER


def test_select_option_with_fallback_uses_matching_selector():
    frame = _FakeSelectFrame({"#secondary": ["Todas", "Banco Uno"]})
    helper = BaseWebFormsPage(_FakePage())

    selected = helper.select_option_with_fallback(
        frame,
        ["#primary", "#secondary"],
        "Banco Uno",
        module_code="CM17",
        field_name="Entidad",
    )

    assert selected == "Banco Uno"
    assert ("select_option", "#secondary", 1) in frame.calls


def test_select_option_with_fallback_uses_first_discovered_option(capsys):
    frame = _FakeSelectFrame({"#secondary": ["Todas", "Banco Uno"]})
    helper = BaseWebFormsPage(_FakePage())

    selected = helper.select_option_with_fallback(
        frame,
        ["#primary", "#secondary"],
        "No existe",
        module_code="CM88",
        field_name="Entidad",
    )

    assert selected == "Todas"
    assert ("select_option", "#secondary", 0) in frame.calls
    assert "Usando 'Todas'" in capsys.readouterr().out


def test_select_option_with_fallback_skips_missing_selects(capsys):
    frame = _FakeSelectFrame({})
    helper = BaseWebFormsPage(_FakePage())

    selected = helper.select_option_with_fallback(
        frame,
        ["#missing"],
        "Todas",
        module_code="MD16",
        field_name="Entidad",
    )

    assert selected is None
    assert not frame.calls
    assert "sin opciones" in capsys.readouterr().out


def test_select_option_with_fallback_waits_for_postback_without_fixed_delay():
    frame = _FakeSelectFrame({"#entity": ["Todas"]})
    helper = BaseWebFormsPage(_FakePage())

    helper.select_option_with_fallback(
        frame,
        ["#entity"],
        "Todas",
        module_code="CM97",
        field_name="Entidad",
    )

    assert ("wait_for_load_state", "domcontentloaded", 10_000) in frame.calls
    assert ("select_wait_for", "#entity", "visible", 10_000) in frame.calls
    assert not any(call[0] == "wait_for_timeout" for call in frame.calls)


def test_select_option_with_fallback_does_not_invoke_postback_from_javascript():
    frame = _FakeSelectFrame({"#entity": ["Todas"]})
    helper = BaseWebFormsPage(_FakePage())

    helper.select_option_with_fallback(
        frame,
        ["#entity"],
        "Todas",
        module_code="CM17",
        field_name="Entidad",
    )

    assert ("select_option", "#entity", 0) in frame.calls
    assert not any(call[0] == "evaluate" for call in frame.calls)


def test_select_option_with_fallback_preserves_read_only_selection(capsys):
    frame = _FakeSelectFrame(
        {"#entity": ["CB COOPERATIVA"]},
        disabled_selectors={"#entity"},
    )
    helper = BaseWebFormsPage(_FakePage())

    selected = helper.select_option_with_fallback(
        frame,
        ["#entity"],
        "Todas",
        module_code="CM17",
        field_name="Entidad",
    )

    assert selected == "CB COOPERATIVA"
    assert not any(call[0] == "select_option" for call in frame.calls)
    assert "solo lectura" in capsys.readouterr().out


def test_click_and_capture_popup_saves_report_and_returns_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    page = _FakePageWithPopup()
    helper = BaseWebFormsPage(page)

    path = helper.click_and_capture_popup(
        _FakeClickTarget(page.calls),
        "CM07",
        "reporte",
        timeout=123,
    )

    assert Path(path).exists()
    assert "cm07_reporte_" in path
    assert ("expect_popup", 123) in page.calls
    assert ("target_click",) in page.calls
    assert ("popup_wait_for_load_state", "load", 123) in page.calls
    assert ("popup_locator", "body") in page.calls
    assert ("wait_for", "body", "visible", 123) in page.calls
    assert not any(call[0] == "popup_wait_for_timeout" for call in page.calls)
    assert ("popup_close",) in page.calls
    assert ("bring_to_front",) in page.calls


def test_click_and_capture_popup_can_be_optional(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    page = _FakePageWithPopup(raise_timeout=True)
    helper = BaseWebFormsPage(page)

    path = helper.click_and_capture_popup(
        _FakeClickTarget(page.calls),
        "CM03",
        "reporte",
        timeout=123,
        optional=True,
    )

    assert path is None
    assert ("target_click",) in page.calls


def test_click_and_capture_popup_reports_load_timeout_and_restores_page(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    page = _FakePageWithPopup(popup_load_timeout=True)
    helper = BaseWebFormsPage(page)

    with pytest.raises(PWTimeout, match="popup no cargado"):
        helper.click_and_capture_popup(
            _FakeClickTarget(page.calls),
            "CM03",
            "reporte",
            timeout=123,
        )

    assert not any(call[0] == "popup_screenshot" for call in page.calls)
    assert ("popup_close",) in page.calls
    assert ("bring_to_front",) in page.calls
