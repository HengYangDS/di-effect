"""Doc freshness policy helpers.

Responsibility: Load doc freshness defaults from policy TOML.
Usage: Import defaults in doc freshness checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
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

DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG = None  # type: object
DOC_FRESHNESS_DEFAULT_CHANGED_ONLY = None  # type: object
DOC_FRESHNESS_DATE_PREFIX_LEN = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_positive_int(raw: object) -> int:
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str):
        value = int(raw.strip())
    else:
        raise TypeError(f'Expected int-like value, got {type(raw).__name__}')
    if value < 1:
        raise ValueError(f'Expected positive int, got {value}')
    return value


def _as_bool(raw: object) -> bool:
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        token = raw.strip().lower()
        if token in {'1', 'true', 'yes', 'y', 'on'}:
            return True
        if token in {'0', 'false', 'no', 'n', 'off'}:
            return False
    raise TypeError(f'Expected bool-like value, got {raw!r}')


def _apply_payload(payload: dict) -> None:
    global DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG  # noqa: PLW0603
    global DOC_FRESHNESS_DEFAULT_CHANGED_ONLY  # noqa: PLW0603
    global DOC_FRESHNESS_DATE_PREFIX_LEN  # noqa: PLW0603

    defaults = payload['defaults']

    raw_governance = defaults['governance_config']
    if not isinstance(raw_governance, str):
        raise TypeError(f'Expected governance_config str, got {type(raw_governance).__name__}')
    DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG = normalize_rel_path(raw_governance)

    DOC_FRESHNESS_DEFAULT_CHANGED_ONLY = _as_bool(defaults['changed_only'])
    DOC_FRESHNESS_DATE_PREFIX_LEN = _as_positive_int(defaults['date_prefix_len'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_FRESHNESS_POLICY_ENV,
    default_rel=DOC_FRESHNESS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
