"""Docker shadow environment helpers.

Responsibility: define the canonical environment forwarding policy for Docker shadow execution.
Usage: call sanitize_shadow_env before forwarding host env into Linux-based shadow commands.
Boundary: pure in-memory mapping normalization only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOCKER_SHADOW_ENV_BLOCKLIST',
    'sanitize_shadow_env',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOCKER_SHADOW_ENV_BLOCKLIST = (
    'APPDATA',
    'COMSPEC',
    'HOME',
    'LOCALAPPDATA',
    'PATH',
    'PATHEXT',
    'PSMODULEPATH',
    'PWD',
    'PYTHONHOME',
    'PYTHONPATH',
    'SYSTEMROOT',
    'TEMP',
    'TMP',
    'USERPROFILE',
    'VIRTUAL_ENV',
    'WINDIR',
)
_DOCKER_SHADOW_ENV_BLOCKLIST_SET = frozenset(DOCKER_SHADOW_ENV_BLOCKLIST)

# ============================================================================
# Public API
# ============================================================================


def sanitize_shadow_env(env: Optional[Mapping[str, str]]) -> Dict[str, str]:
    """Return only env entries that are safe to forward into Docker shadow runs.

    Args:
        env (Optional[Mapping[str, str]]): Candidate environment mapping.

    Returns:
        Dict[str, str]: Filtered environment entries safe for shadow execution.
    """
    if not env:
        return {}
    sanitized: Dict[str, str] = {}
    for key, value in env.items():
        token = str(key or '').strip()
        if not token or token.upper() in _DOCKER_SHADOW_ENV_BLOCKLIST_SET:
            continue
        text = str(value or '').strip()
        if not text:
            continue
        sanitized[token] = text
    return sanitized
