"""Changed-scope CLI argument model.

Responsibility: define the immutable payload returned by changed-scope CLI parsing.
Usage: import in changed-scope check runners and the shared parser.
Boundary: data model only; token parsing stays in arguments.py.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional
from typing import Sequence

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ChangedScopeCliArgs:
    """Parsed changed-scope CLI argument payload."""

    values: Dict[str, object] = field(factory=dict)
    changed_only: bool = False
    base: Optional[str] = None
    head: Optional[str] = None
    paths: Sequence[str] = field(factory=tuple, converter=tuple)
    help_requested: bool = False
    error: Optional[str] = None

    def __getattr__(self, name: str) -> object:
        """Resolve command-owned extra option values by attribute name."""
        if name in self.values:
            return self.values[name]
        raise AttributeError(name)
