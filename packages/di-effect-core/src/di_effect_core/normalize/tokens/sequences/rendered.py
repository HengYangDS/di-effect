"""Rendered-value sequence token helpers.

Responsibility: render scalar-or-sequence values without stripping or semantic coercion.
Usage: import when explicit falsey rendered values must be preserved.
Boundary: rendered-value collection only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_core.normalize.tokens.sequences._iteration import _iter_group_rendered_values

# ============================================================================
# Public API
# ============================================================================


def rendered_values(values: object) -> List[str]:
    """Return exact rendered values from one scalar-or-sequence value."""
    return list(_iter_group_rendered_values(values))


def unique_rendered_values(values: object) -> List[str]:
    """Return unique exact rendered values from one scalar-or-sequence value."""
    tokens: List[str] = []
    seen = set()
    for token in _iter_group_rendered_values(values):
        if token in seen:
            continue
        seen.add(token)
        tokens.append(token)
    return tokens
