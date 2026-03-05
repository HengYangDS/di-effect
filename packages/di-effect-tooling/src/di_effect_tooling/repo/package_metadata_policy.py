"""Package metadata policy helpers.

Responsibility: Load canonical package metadata source from policy TOML.
Usage: Import constants in package metadata checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.policy_loader import load_toml_policy

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PACKAGE_METADATA_CANONICAL_PACKAGE',
    'PACKAGE_METADATA_POLICY_DEFAULT_PATH',
    'PACKAGE_METADATA_POLICY_ENV',
    'PACKAGE_METADATA_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_METADATA_POLICY_ENV = 'DI_EFFECT_PACKAGE_METADATA_POLICY_PATH'
PACKAGE_METADATA_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/package_metadata.toml')
PACKAGE_METADATA_POLICY_PATH = PACKAGE_METADATA_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_CANONICAL_PACKAGE = CORE_PACKAGE

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global PACKAGE_METADATA_CANONICAL_PACKAGE  # noqa: PLW0603

    defaults = payload.get('defaults')
    if not isinstance(defaults, dict):
        return
    canonical = defaults.get('canonical_package')
    if isinstance(canonical, str) and canonical.strip():
        PACKAGE_METADATA_CANONICAL_PACKAGE = canonical.strip()


# ============================================================================
# Module State
# ============================================================================

PACKAGE_METADATA_CANONICAL_PACKAGE = _DEFAULT_CANONICAL_PACKAGE

_POLICY_PAYLOAD = load_toml_policy(
    env_key=PACKAGE_METADATA_POLICY_ENV,
    default_rel=PACKAGE_METADATA_POLICY_DEFAULT_PATH,
)
if _POLICY_PAYLOAD is not None:
    _apply_payload(_POLICY_PAYLOAD)
