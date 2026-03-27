"""Section-governance policy defaults.

Responsibility: Load section-governance default paths and profile names from TOML.
Usage: Import constants in section-governance related scripts.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.repo.policy_loader import load_toml_policy
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH',
    'SECTION_GOVERNANCE_EXCEPTION_REGISTRY_DEFAULT_PATH',
    'SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH',
    'SECTION_GOVERNANCE_POLICY_DEFAULT_PATH',
    'SECTION_GOVERNANCE_POLICY_ENV',
    'SECTION_GOVERNANCE_POLICY_PATH',
    'SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE',
    'SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

SECTION_GOVERNANCE_POLICY_ENV = 'DI_EFFECT_SECTION_GOVERNANCE_POLICY_PATH'
SECTION_GOVERNANCE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/section_governance.toml')
SECTION_GOVERNANCE_POLICY_PATH = SECTION_GOVERNANCE_POLICY_DEFAULT_PATH.as_posix()
SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH = SECTION_GOVERNANCE_POLICY_DEFAULT_PATH.as_posix()
SECTION_GOVERNANCE_EXCEPTION_REGISTRY_DEFAULT_PATH = (
    '.config/tooling/repo/section_governance_exceptions.toml'
)

SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH: object
SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH: object
SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_optional_rel_path(raw: object) -> Optional[str]:
    """Return normalized optional relative path token.

    Args:
        raw (object): Candidate path token.

    Returns:
        Optional[str]: Normalized path token, or None when the input is invalid or empty.
    """
    if not isinstance(raw, str):
        return None
    token = normalize_rel_path(raw)
    return token or None


def _as_optional_name(raw: object) -> Optional[str]:
    """Return normalized optional profile name.

    Args:
        raw (object): Candidate profile name.

    Returns:
        Optional[str]: Normalized profile name, or None when the input is invalid or empty.
    """
    if not isinstance(raw, str):
        return None
    token = raw.strip()
    return token or None


def _apply_payload(payload: dict) -> None:
    """Apply payload values into module state.

    Args:
        payload (dict): Parsed policy payload.
    """
    global SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE  # noqa: PLW0603

    meta = payload.get('meta')
    if not isinstance(meta, dict):
        meta = {}
    SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH = (
        _as_optional_rel_path(meta.get('exception_registry'))
        or SECTION_GOVERNANCE_EXCEPTION_REGISTRY_DEFAULT_PATH
    )
    SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH = _as_optional_rel_path(
        meta.get('trend_baseline')
    )
    SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE = (
        _as_optional_name(meta.get('root_critical_profile')) or 'root-critical'
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy(
    env_key=SECTION_GOVERNANCE_POLICY_ENV,
    default_rel=SECTION_GOVERNANCE_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD if isinstance(_POLICY_PAYLOAD, dict) else {})
