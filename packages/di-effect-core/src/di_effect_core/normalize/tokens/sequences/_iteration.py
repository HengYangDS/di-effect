"""Private sequence token iteration helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.normalize.tokens.text import value_token

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_group_rendered_values(group: object) -> Iterable[str]:
    if group is None:
        return ()
    if isinstance(group, str):
        values = [group]
    elif isinstance(group, (list, tuple, set)):
        values = list(group)
    else:
        values = [group]
    return _iter_rendered_values(values)


def _iter_group_value_tokens(group: object) -> Iterable[str]:
    if isinstance(group, str):
        values = [group]
    elif isinstance(group, (list, tuple, set)):
        values = list(group)
    else:
        return ()
    return _iter_value_tokens(values)


def _iter_group_text_tokens(group: object, *, split_commas: bool) -> Iterable[str]:
    if group is None:
        return ()
    if isinstance(group, str):
        values = group.split(',') if split_commas else [group]
    elif isinstance(group, (list, tuple, set)):
        values = list(group)
    else:
        values = [group]
    return _iter_text_tokens(values)


def _iter_rendered_values(values: Iterable[object]) -> Iterable[str]:
    for value in values:
        yield str(value)


def _iter_value_tokens(values: Iterable[object]) -> Iterable[str]:
    for value in values:
        token = value_token(value)
        if token:
            yield token


def _iter_text_tokens(values: Iterable[object]) -> Iterable[str]:
    for value in values:
        token = text_token(value)
        if token:
            yield token
