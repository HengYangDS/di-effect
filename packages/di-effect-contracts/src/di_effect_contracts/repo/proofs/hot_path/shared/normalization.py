"""Native hot-path proof-pack normalization helpers.

Responsibility: normalize scalar text, token collections, and shape dimensions.
Usage: import from native hot-path proof record constructors.
Boundary: pure value normalization only; no validation policy, IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

# ============================================================================
# Public API
# ============================================================================


def normalize_hot_path_text(value: object) -> str:
    """Return normalized native hot-path text."""
    return str(value or '').strip()


def normalize_hot_path_tokens(value: object) -> tuple[str, ...]:
    """Return normalized native hot-path token refs."""
    if value in (None, ''):
        return ()
    if isinstance(value, str):
        raw_values: Iterable[object] = (value,)
    elif isinstance(value, Iterable):
        raw_values = value
    else:
        raw_values = (value,)
    return tuple(token for token in (normalize_hot_path_text(item) for item in raw_values) if token)


def normalize_hot_path_shape(value: object) -> tuple[int, ...]:
    """Return normalized positive integer shape dimensions."""
    if value in (None, ''):
        return ()
    if isinstance(value, str):
        raw_values: Iterable[object] = value.split(',')
    elif isinstance(value, Iterable):
        raw_values = value
    else:
        raw_values = (value,)
    dimensions = []
    for item in raw_values:
        item_text = str(item).strip()
        if item_text:
            dimensions.append(int(item_text))
    return tuple(dimensions)
