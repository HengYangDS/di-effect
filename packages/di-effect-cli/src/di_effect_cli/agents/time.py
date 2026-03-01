"""ACP-2 time compatibility shim.

Responsibility: Preserve legacy import path for ACP-2 time helpers.
Usage: Import from di_effect_cli.agents.time (legacy path).
Boundary: Re-exports di_effect_cli.agents.core.time only.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.core.time import parse_ts

# ============================================================================
# Exports
# ============================================================================

_LEGACY_SHIM = True

__all__ = [
    'now_ts',
    'parse_ts',
]
