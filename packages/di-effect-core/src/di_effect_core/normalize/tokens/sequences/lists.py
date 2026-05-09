"""Concrete-list token helpers.

Responsibility: normalize concrete list values while preserving list-only contracts.
Usage: import when non-list values must normalize to an empty token set.
Boundary: concrete-list tokenization only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_core.normalize.tokens.sequences._iteration import _iter_text_tokens
from di_effect_core.normalize.tokens.sequences._iteration import _iter_value_tokens

# ============================================================================
# Public API
# ============================================================================


def list_tokens(values: object) -> List[str]:
    """Return stripped rendered tokens from one concrete list, preserving duplicates."""
    if not isinstance(values, list):
        return []
    return list(_iter_value_tokens(values))


def merge_list_tokens(*groups: object) -> List[str]:
    """Return unique text tokens from concrete list groups."""
    tokens: List[str] = []
    seen = set()
    for group in groups:
        if not isinstance(group, list):
            continue
        for token in _iter_text_tokens(group):
            if token in seen:
                continue
            seen.add(token)
            tokens.append(token)
    return tokens


def sorted_list_tokens(values: object) -> List[str]:
    """Return sorted unique stripped rendered tokens from one concrete list."""
    if not isinstance(values, list):
        return []
    return sorted(set(_iter_value_tokens(values)))
