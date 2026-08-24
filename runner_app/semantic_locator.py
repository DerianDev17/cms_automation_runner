"""Resolución segura de controles por selector aprobado u objetivo visible."""

from __future__ import annotations


class SemanticLocatorError(RuntimeError):
    """El objetivo visible no identifica un único control verificable."""


def _unique_candidate(locator, *, target: str):
    count = locator.count()
    if count == 0:
        return None
    if count == 1:
        return locator.first

    visible = []
    for index in range(count):
        item = locator.nth(index)
        if item.is_visible():
            visible.append(item)
    if len(visible) == 1:
        return visible[0]
    raise SemanticLocatorError(
        f"Objetivo ambiguo '{target}': se encontraron {count} controles"
    )


def resolve_step_locator(
    frame,
    *,
    action: str,
    selector: str | None = None,
    target: str | None = None,
):
    """Prioriza el selector aprobado y luego localizadores semánticos únicos."""
    normalized_selector = (selector or "").strip()
    if normalized_selector:
        return frame.locator(normalized_selector).first

    normalized_target = (target or "").strip()
    if not normalized_target:
        raise SemanticLocatorError("El paso requiere selector u objetivo semántico")

    if action == "click":
        candidates = [
            frame.get_by_role("button", name=normalized_target, exact=False),
            frame.get_by_role("link", name=normalized_target, exact=False),
            frame.get_by_role("menuitem", name=normalized_target, exact=False),
            frame.get_by_text(normalized_target, exact=False),
        ]
        fallback = candidates[-1]
    elif action == "fill":
        candidates = [
            frame.get_by_label(normalized_target, exact=False),
            frame.get_by_placeholder(normalized_target, exact=False),
            frame.get_by_role("textbox", name=normalized_target, exact=False),
        ]
        fallback = candidates[0]
    elif action == "select":
        candidates = [
            frame.get_by_label(normalized_target, exact=False),
            frame.get_by_role("combobox", name=normalized_target, exact=False),
        ]
        fallback = candidates[0]
    elif action == "assert":
        candidates = [
            frame.get_by_role("heading", name=normalized_target, exact=False),
            frame.get_by_role("alert", name=normalized_target, exact=False),
            frame.get_by_text(normalized_target, exact=False),
        ]
        fallback = candidates[-1]
    else:
        raise SemanticLocatorError(
            f"La acción '{action}' no admite resolución semántica"
        )

    for candidate in candidates:
        resolved = _unique_candidate(candidate, target=normalized_target)
        if resolved is not None:
            return resolved

    # La acción posterior conserva el auto-wait de Playwright para contenido tardío.
    return fallback.first
