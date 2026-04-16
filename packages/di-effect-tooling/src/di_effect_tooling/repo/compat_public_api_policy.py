"""Compat public API policy helpers.

Responsibility: Load compat public-export scan targets from policy TOML.
Usage: Import constants in compat public API checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'COMPAT_PUBLIC_API_POLICY_DEFAULT_PATH',
    'COMPAT_PUBLIC_API_POLICY_ENV',
    'COMPAT_PUBLIC_API_POLICY_PATH',
    'COMPAT_PUBLIC_API_TARGET_MODULES',
]

# ============================================================================
# Types and Constants
# ============================================================================

COMPAT_PUBLIC_API_POLICY_ENV = 'DI_EFFECT_COMPAT_PUBLIC_API_POLICY_PATH'
COMPAT_PUBLIC_API_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/compat_public_api.toml')
COMPAT_PUBLIC_API_POLICY_PATH = COMPAT_PUBLIC_API_POLICY_DEFAULT_PATH.as_posix()

COMPAT_PUBLIC_API_TARGET_MODULES = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _apply_payload(payload: dict) -> None:
    global COMPAT_PUBLIC_API_TARGET_MODULES  # noqa: PLW0603

    scan = payload['scan']
    COMPAT_PUBLIC_API_TARGET_MODULES = _as_string_tuple(scan['target_modules'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=COMPAT_PUBLIC_API_POLICY_ENV,
    default_rel=COMPAT_PUBLIC_API_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
