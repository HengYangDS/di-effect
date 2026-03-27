"""Package metadata policy helpers.

Responsibility: Load canonical package metadata source from policy TOML.
Usage: Import constants in package metadata checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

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

PACKAGE_METADATA_CANONICAL_PACKAGE: object

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.

    Raises:
        TypeError: Raised when the canonical package value is not a string.
        ValueError: Raised when the canonical package value is empty.
    """
    global PACKAGE_METADATA_CANONICAL_PACKAGE  # noqa: PLW0603

    defaults = payload['defaults']
    canonical = defaults['canonical_package']
    if not isinstance(canonical, str):
        raise TypeError(f'Expected defaults.canonical_package str, got {type(canonical).__name__}')
    token = canonical.strip()
    if not token:
        raise ValueError('defaults.canonical_package must be non-empty')
    PACKAGE_METADATA_CANONICAL_PACKAGE = token


_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PACKAGE_METADATA_POLICY_ENV,
    default_rel=PACKAGE_METADATA_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
