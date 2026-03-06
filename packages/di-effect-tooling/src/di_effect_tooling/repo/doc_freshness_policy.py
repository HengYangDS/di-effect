"""Doc freshness policy helpers.

Responsibility: Load doc freshness defaults from policy TOML.
Usage: Import defaults in doc freshness checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_FRESHNESS_DATE_PREFIX_LEN',
    'DOC_FRESHNESS_DEFAULT_CHANGED_ONLY',
    'DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG',
    'DOC_FRESHNESS_POLICY_DEFAULT_PATH',
    'DOC_FRESHNESS_POLICY_ENV',
    'DOC_FRESHNESS_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_FRESHNESS_POLICY_ENV = 'DI_EFFECT_DOC_FRESHNESS_POLICY_PATH'
DOC_FRESHNESS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_freshness.toml')
DOC_FRESHNESS_POLICY_PATH = DOC_FRESHNESS_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_GOVERNANCE_CONFIG = ''
_DEFAULT_CHANGED_ONLY = False
_DEFAULT_DATE_PREFIX_LEN = 1

# ============================================================================
# Private Helpers
# ============================================================================


def _as_positive_int(raw: object, *, fallback: int) -> int:
    """Convert integer-like input into positive integer.

    Args:
        raw (object): Candidate integer-like value.
        fallback (int): Fallback integer value.

    Returns:
        int: Parsed positive integer, or fallback.
    """
    if isinstance(raw, int):
        return raw if raw >= 1 else fallback
    if isinstance(raw, str):
        try:
            parsed = int(raw.strip())
        except ValueError:
            return fallback
        return parsed if parsed >= 1 else fallback
    return fallback


def _as_bool(raw: object, *, fallback: bool) -> bool:
    """Convert boolean-like input.

    Args:
        raw (object): Candidate boolean-like value.
        fallback (bool): Fallback boolean value.

    Returns:
        bool: Parsed boolean value.
    """
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        token = raw.strip().lower()
        if token in {'1', 'true', 'yes', 'y', 'on'}:
            return True
        if token in {'0', 'false', 'no', 'n', 'off'}:
            return False
    return fallback


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG  # noqa: PLW0603
    global DOC_FRESHNESS_DEFAULT_CHANGED_ONLY  # noqa: PLW0603
    global DOC_FRESHNESS_DATE_PREFIX_LEN  # noqa: PLW0603

    defaults = payload.get('defaults')
    if not isinstance(defaults, dict):
        return

    raw_governance = defaults.get('governance_config')
    if isinstance(raw_governance, str):
        token = normalize_rel_path(raw_governance)
        if token:
            DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG = token

    DOC_FRESHNESS_DEFAULT_CHANGED_ONLY = _as_bool(
        defaults.get('changed_only'),
        fallback=_DEFAULT_CHANGED_ONLY,
    )
    DOC_FRESHNESS_DATE_PREFIX_LEN = _as_positive_int(
        defaults.get('date_prefix_len'),
        fallback=_DEFAULT_DATE_PREFIX_LEN,
    )


# ============================================================================
# Module State
# ============================================================================

DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG = _DEFAULT_GOVERNANCE_CONFIG
DOC_FRESHNESS_DEFAULT_CHANGED_ONLY = _DEFAULT_CHANGED_ONLY
DOC_FRESHNESS_DATE_PREFIX_LEN = _DEFAULT_DATE_PREFIX_LEN

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=DOC_FRESHNESS_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_GOVERNANCE_CONFIG = DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG
_DEFAULT_CHANGED_ONLY = DOC_FRESHNESS_DEFAULT_CHANGED_ONLY
_DEFAULT_DATE_PREFIX_LEN = DOC_FRESHNESS_DATE_PREFIX_LEN

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=DOC_FRESHNESS_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
