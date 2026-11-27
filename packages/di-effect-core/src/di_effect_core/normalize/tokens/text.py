"""Text token normalization helpers.

Responsibility: normalize scalar values into deterministic text tokens.
Usage: import from projection code that needs permissive text coercion.
Boundary: text-only coercion; list, path, numeric, and boolean helpers live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

# ============================================================================
# Public API
# ============================================================================


def text_token(value: object) -> str:
    """Return one stripped text token, or ``''`` for falsey projection values."""
    return str(value or "").strip()


def collapsed_text_token(value: object) -> str:
    """Return one stripped text token with internal whitespace collapsed."""
    return " ".join(text_token(value).split())


def first_text_token(*values: object) -> str:
    """Return the first non-empty stripped text token from a fallback chain."""
    for value in values:
        token = text_token(value)
        if token:
            return token
    return ""


def has_text_token(value: object) -> bool:
    """Return whether one value has a non-empty stripped text token."""
    return bool(text_token(value))


def text_token_is(value: object, expected: str) -> bool:
    """Return whether one value normalizes to the expected text token."""
    return text_token(value) == expected


def text_token_in(value: object, allowed: Iterable[str]) -> bool:
    """Return whether one value normalizes to a member of the allowed token set."""
    return text_token(value) in set(allowed)


def value_token(value: object) -> str:
    """Return one stripped rendered token, preserving explicit falsey values."""
    return str(value).strip()
