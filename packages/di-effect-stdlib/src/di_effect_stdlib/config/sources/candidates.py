"""Configuration source candidates.

Responsibility: Define resolved candidate values with metadata so resolution stays consistent.
Usage: Use to carry values selected from sources.
Boundary: No registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ConfigCandidate',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class ConfigCandidate:
    """Resolved configuration value with source metadata.

    Attributes:
        value (Any): Resolved configuration value.
        source (str): Source identifier that produced the value.
    """

    value: Any
    source: str
