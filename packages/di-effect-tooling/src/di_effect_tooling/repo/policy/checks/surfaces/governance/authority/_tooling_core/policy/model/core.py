"""Tooling core family model."""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ToolingCoreFamily:
    """One named di-effect-core family and its canonical module prefixes."""

    name: str
    module_prefixes: Tuple[str, ...] = field(factory=tuple, converter=tuple)
