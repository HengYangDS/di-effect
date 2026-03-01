"""ACP-2 identity compatibility shim.

Responsibility: Preserve legacy import path for ACP-2 identity helpers.
Usage: Import from di_effect_cli.agents.identity (legacy path).
Boundary: Re-exports di_effect_cli.agents.core.identity only.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import validate_task_id

# ============================================================================
# Exports
# ============================================================================

_LEGACY_SHIM = True

__all__ = [
    'get_agent_id',
    'validate_task_id',
]
