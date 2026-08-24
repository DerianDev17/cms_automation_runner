import pytest

from cms_automation.runner_app.semantic_locator import (
    SemanticLocatorError,
    resolve_step_locator,
)


class _FakeLocator:
    def __init__(self, name, matches=0, visible_indexes=()):
        self.name = name
        self.matches = matches
        self.visible_indexes = set(visible_indexes)
        self.index = None

    @property
    def first(self):
        return self.nth(0)

    def count(self):
        return self.matches

    def nth(self, index):
        locator = _FakeLocator(self.name, self.matches, self.visible_indexes)
        locator.index = index
        return locator

    def is_visible(self):
        return self.index in self.visible_indexes


class _FakeFrame:
    def __init__(self, matches=None):
        self.matches = matches or {}

    def _locator(self, strategy, target):
        count, visible = self.matches.get((strategy, target), (0, ()))
        return _FakeLocator(f"{strategy}:{target}", count, visible)

    def locator(self, selector):
        return self._locator("selector", selector)

    def get_by_role(self, role, *, name, exact=False):
        return self._locator(f"role:{role}", name)

    def get_by_label(self, target, *, exact=False):
        return self._locator("label", target)

    def get_by_placeholder(self, target, *, exact=False):
        return self._locator("placeholder", target)

    def get_by_text(self, target, *, exact=False):
        return self._locator("text", target)


def test_semantic_click_prefers_unique_accessible_button():
    frame = _FakeFrame({("role:button", "Solicitar"): (1, (0,))})

    locator = resolve_step_locator(frame, action="click", target="Solicitar")

    assert locator.name == "role:button:Solicitar"


def test_semantic_fill_uses_field_label():
    frame = _FakeFrame({("label", "Cantidad de tarjetas"): (1, (0,))})

    locator = resolve_step_locator(
        frame,
        action="fill",
        target="Cantidad de tarjetas",
    )

    assert locator.name == "label:Cantidad de tarjetas"


def test_semantic_locator_rejects_ambiguous_visible_controls():
    frame = _FakeFrame({("role:button", "Guardar"): (2, (0, 1))})

    with pytest.raises(SemanticLocatorError, match="ambiguo"):
        resolve_step_locator(frame, action="click", target="Guardar")


def test_explicit_selector_keeps_priority_over_semantic_target():
    frame = _FakeFrame({("selector", "#guardar"): (1, (0,))})

    locator = resolve_step_locator(
        frame,
        action="click",
        selector="#guardar",
        target="Guardar",
    )

    assert locator.name == "selector:#guardar"


def test_semantic_locator_requires_selector_or_target():
    with pytest.raises(SemanticLocatorError, match="selector u objetivo"):
        resolve_step_locator(_FakeFrame(), action="click")
