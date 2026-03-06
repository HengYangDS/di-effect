"""Python 3.6 compatibility policy helpers.

Responsibility: Load Python 3.6 compatibility scan defaults from policy TOML.
Usage: Import constants in py36 compatibility checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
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

_DEFAULT_EXTRA_ROOTS = ()
_DEFAULT_EXCLUDE_GLOBS = ()
_DEFAULT_DIFF_BASE = ''

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object,
    *,
    fallback: Sequence[str],
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert raw list payload into normalized string tuple.

    Args:
        raw (object): Candidate list payload.
        fallback (Sequence[str]): Fallback tuple source.
        normalize_paths (bool): Whether to normalize entries as relative paths.

    Returns:
        Tuple[str, ...]: Parsed tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global PY36_COMPAT_EXTRA_ROOTS  # noqa: PLW0603
    global PY36_COMPAT_EXCLUDE_GLOBS  # noqa: PLW0603
    global PY36_COMPAT_DEFAULT_BASE  # noqa: PLW0603

    scan = payload.get('scan')
    if isinstance(scan, dict):
        PY36_COMPAT_EXTRA_ROOTS = _as_string_tuple(
            scan.get('extra_roots'),
            fallback=_DEFAULT_EXTRA_ROOTS,
            normalize_paths=True,
        )
        PY36_COMPAT_EXCLUDE_GLOBS = _as_string_tuple(
            scan.get('exclude_globs'),
            fallback=_DEFAULT_EXCLUDE_GLOBS,
            normalize_paths=True,
        )

    diff = payload.get('diff')
    if isinstance(diff, dict):
        raw_base = diff.get('default_base')
        if isinstance(raw_base, str) and raw_base.strip():
            PY36_COMPAT_DEFAULT_BASE = raw_base.strip()


# ============================================================================
# Module State
# ============================================================================

PY36_COMPAT_EXTRA_ROOTS = tuple(_DEFAULT_EXTRA_ROOTS)
PY36_COMPAT_EXCLUDE_GLOBS = tuple(_DEFAULT_EXCLUDE_GLOBS)
PY36_COMPAT_DEFAULT_BASE = _DEFAULT_DIFF_BASE

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=PY36_COMPAT_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_EXTRA_ROOTS = PY36_COMPAT_EXTRA_ROOTS
_DEFAULT_EXCLUDE_GLOBS = PY36_COMPAT_EXCLUDE_GLOBS
_DEFAULT_DIFF_BASE = PY36_COMPAT_DEFAULT_BASE

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=PY36_COMPAT_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
