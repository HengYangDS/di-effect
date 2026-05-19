"""Compact CLI argument models.

Responsibility: define immutable payloads returned by compact CLI parsers.
Usage: import from parsing logic and focused parser tests.
Boundary: data models only; token parsing stays in arguments.py.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class CompactCliArgs:
    """Parsed compact CLI argument payload."""

    values: dict[str, object] = field(factory=dict)
    positionals: Sequence[str] = field(factory=tuple, converter=tuple)
    help_requested: bool = False
    error: str | None = None


@frozen
class CompactCliArgsWithIntegerOptions:
    """Parsed compact CLI arguments plus normalized integer option values."""

    values: dict[str, object] = field(factory=dict)
    integer_values: dict[str, int] = field(factory=dict)
    positionals: Sequence[str] = field(factory=tuple, converter=tuple)
