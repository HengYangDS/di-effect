"""ACP-2 time compatibility shim.

Responsibility: Preserve legacy import path for ACP-2 time helpers.
Usage: Import from di_effect_cli.agents.time (legacy path).
Boundary: Re-exports di_effect_cli.agents.core.time only.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.agents._legacy_shim import export_legacy_shim

# ============================================================================
# Exports
# ============================================================================

export_legacy_shim(
    globals(),
    'di_effect_cli.agents.core.time',
    (
        'now_ts',
        'parse_ts',
    ),
)
