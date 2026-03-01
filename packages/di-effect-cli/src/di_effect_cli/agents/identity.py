"""ACP-2 identity compatibility shim.

Responsibility: Preserve legacy import path for ACP-2 identity helpers.
Usage: Import from di_effect_cli.agents.identity (legacy path).
Boundary: Re-exports di_effect_cli.agents.core.identity only.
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
    'di_effect_cli.agents.core.identity',
    (
        'get_agent_id',
        'validate_task_id',
    ),
)
