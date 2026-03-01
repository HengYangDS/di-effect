"""ACP-2 constants compatibility shim.

Responsibility: Preserve legacy import path for ACP-2 constants.
Usage: Import from di_effect_cli.agents.constants (legacy path).
Boundary: Re-exports di_effect_cli.agents.core.constants only.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.agents.core import constants as _core_constants

# ============================================================================
# Exports
# ============================================================================

AGENT_ID_REQUIRED_MESSAGE = _core_constants.AGENT_ID_REQUIRED_MESSAGE
DEFAULT_CLAIM_TTL_MIN = _core_constants.DEFAULT_CLAIM_TTL_MIN
DEFAULT_GIT_CONFIG = _core_constants.DEFAULT_GIT_CONFIG
DEFAULT_SCORE_CONFIG = _core_constants.DEFAULT_SCORE_CONFIG
OVERLAP_PREVIEW_LIMIT = _core_constants.OVERLAP_PREVIEW_LIMIT
PRIORITY_MAX = _core_constants.PRIORITY_MAX
PRIORITY_MIN = _core_constants.PRIORITY_MIN
STATUS_LABELS = _core_constants.STATUS_LABELS
STATUS_ORDER = _core_constants.STATUS_ORDER
TASK_ID_RE = _core_constants.TASK_ID_RE

__all__ = [
    'AGENT_ID_REQUIRED_MESSAGE',
    'DEFAULT_CLAIM_TTL_MIN',
    'DEFAULT_GIT_CONFIG',
    'DEFAULT_SCORE_CONFIG',
    'OVERLAP_PREVIEW_LIMIT',
    'PRIORITY_MAX',
    'PRIORITY_MIN',
    'STATUS_LABELS',
    'STATUS_ORDER',
    'TASK_ID_RE',
]
