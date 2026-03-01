"""ACP-2 config compatibility shim.

Responsibility: Preserve legacy import path for ACP-2 config helpers.
Usage: Import from di_effect_cli.agents.config (legacy path).
Boundary: Re-exports di_effect_cli.agents.core.config only.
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
    'di_effect_cli.agents.core.config',
    (
        'load_git_config',
        'load_score_config',
    ),
)
