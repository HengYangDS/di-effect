"""Python 3.6 compatibility policy helpers.

Responsibility: Load Python 3.6 compatibility scan defaults from policy TOML.
Usage: Import constants in py36 compatibility checks.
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
    'PY36_COMPAT_DEFAULT_BASE',
    'PY36_COMPAT_EXCLUDE_GLOBS',
    'PY36_COMPAT_EXTRA_ROOTS',
    'PY36_COMPAT_POLICY_DEFAULT_PATH',
    'PY36_COMPAT_POLICY_ENV',
    'PY36_COMPAT_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

PY36_COMPAT_POLICY_ENV = 'DI_EFFECT_PY36_COMPAT_POLICY_PATH'
PY36_COMPAT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/py36_compat.toml')
PY36_COMPAT_POLICY_PATH = PY36_COMPAT_POLICY_DEFAULT_PATH.as_posix()

PY36_COMPAT_EXTRA_ROOTS: object
PY36_COMPAT_EXCLUDE_GLOBS: object
PY36_COMPAT_DEFAULT_BASE: object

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
    global PY36_COMPAT_EXTRA_ROOTS  # noqa: PLW0603
    global PY36_COMPAT_EXCLUDE_GLOBS  # noqa: PLW0603
    global PY36_COMPAT_DEFAULT_BASE  # noqa: PLW0603

    scan = payload['scan']
    PY36_COMPAT_EXTRA_ROOTS = _as_string_tuple(
        scan['extra_roots'],
        normalize_paths=True,
    )
    PY36_COMPAT_EXCLUDE_GLOBS = _as_string_tuple(
        scan['exclude_globs'],
        normalize_paths=True,
    )

    diff = payload['diff']
    raw_base = diff['default_base']
    if not isinstance(raw_base, str):
        raise TypeError(f'Expected default_base str, got {type(raw_base).__name__}')
    PY36_COMPAT_DEFAULT_BASE = raw_base.strip()


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PY36_COMPAT_POLICY_ENV,
    default_rel=PY36_COMPAT_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
