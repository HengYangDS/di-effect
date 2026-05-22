"""Tooling core family model."""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ToolingCoreFamily:
    """One named di-effect-core family and its canonical module prefixes."""

    name: str
    module_prefixes: tuple[str, ...] = field(factory=tuple, converter=tuple)
