"""Text-sequence token helpers.

Responsibility: normalize scalar-or-sequence values into text-token collections.
Usage: import when projection code accepts loose scalar/list inputs.
Boundary: text sequence collection only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_core.normalize.tokens.sequences._iteration import _iter_group_text_tokens
from di_effect_core.normalize.tokens.sequences._iteration import _iter_group_value_tokens

# ============================================================================
# Public API
# ============================================================================


def collect_value_tokens(*groups: object) -> List[str]:
    """Return unique stripped rendered tokens from string-or-sequence groups."""
    tokens: List[str] = []
    seen = set()
    for group in groups:
        for token in _iter_group_value_tokens(group):
            if token in seen:
                continue
            seen.add(token)
            tokens.append(token)
    return tokens


def text_values(values: object, *, split_commas: bool = False) -> List[str]:
    """Return non-empty stripped text tokens without de-duplication."""
    return list(_iter_group_text_tokens(values, split_commas=split_commas))


def text_tokens(values: object, *, split_commas: bool = False) -> List[str]:
    """Return unique text tokens from one scalar-or-sequence value, preserving first-seen order."""
    return collect_text_tokens(values, split_commas=split_commas)


def sorted_text_tokens(values: object, *, split_commas: bool = False) -> List[str]:
    """Return sorted unique text tokens from one scalar-or-sequence value."""
    return sorted(set(text_values(values, split_commas=split_commas)))


def collect_text_tokens(*groups: object, split_commas: bool = False) -> List[str]:
    """Return unique text tokens from scalar-or-sequence groups."""
    tokens: List[str] = []
    seen = set()
    for group in groups:
        for token in _iter_group_text_tokens(group, split_commas=split_commas):
            if token in seen:
                continue
            seen.add(token)
            tokens.append(token)
    return tokens
