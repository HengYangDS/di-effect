"""Changed-scope CLI argument model.

Responsibility: define the immutable payload returned by changed-scope CLI parsing.
Usage: import in changed-scope check runners and the shared parser.
Boundary: data model only; token parsing stays in arguments.py.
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
class ChangedScopeCliArgs:
    """Parsed changed-scope CLI argument payload."""

    values: dict[str, object] = field(factory=dict)
    changed_only: bool = False
    base: str | None = None
    head: str | None = None
    paths: Sequence[str] = field(factory=tuple, converter=tuple)
    help_requested: bool = False
    error: str | None = None

    def __getattr__(self, name: str) -> object:
        """Resolve command-owned extra option values by attribute name."""
        if name in self.values:
            return self.values[name]
        raise AttributeError(name)
