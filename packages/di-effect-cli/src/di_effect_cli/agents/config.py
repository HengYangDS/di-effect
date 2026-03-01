"""ACP-2 config compatibility shim.

Responsibility: Preserve legacy import path for ACP-2 config helpers.
Usage: Import from di_effect_cli.agents.config (legacy path).
Boundary: Re-exports di_effect_cli.agents.core.config only.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.agents.core.config import load_git_config
from di_effect_cli.agents.core.config import load_score_config

# ============================================================================
# Exports
# ============================================================================

_LEGACY_SHIM = True

__all__ = [
    'load_git_config',
    'load_score_config',
]
