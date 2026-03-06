"""Spec deltas policy helpers.

Responsibility: Load spec/code/ignore path prefix rules from policy TOML.
Usage: Import constants in spec delta checks.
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
    'CODE_PREFIXES',
    'IGNORED_PREFIXES',
    'SPEC_DELTAS_POLICY_DEFAULT_PATH',
    'SPEC_DELTAS_POLICY_ENV',
    'SPEC_DELTAS_POLICY_PATH',
    'SPEC_PREFIXES',
]

# ============================================================================
# Types and Constants
# ============================================================================

SPEC_DELTAS_POLICY_ENV = 'DI_EFFECT_SPEC_DELTAS_POLICY_PATH'
SPEC_DELTAS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/spec_deltas.toml')
SPEC_DELTAS_POLICY_PATH = SPEC_DELTAS_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_SPEC_PREFIXES = ()
_DEFAULT_CODE_PREFIXES = ()
_DEFAULT_IGNORED_PREFIXES = ()

# ============================================================================
# Private Helpers
# ============================================================================


def _as_prefix_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert a raw list into normalized prefix tuple.

    Args:
        raw (object): Candidate list value.
        fallback (Sequence[str]): Fallback tuple source.

    Returns:
        Tuple[str, ...]: Normalized prefix tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = normalize_rel_path(item).strip()
        if token and not token.endswith('/'):
            token = token + '/'
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global SPEC_PREFIXES  # noqa: PLW0603
    global CODE_PREFIXES  # noqa: PLW0603
    global IGNORED_PREFIXES  # noqa: PLW0603

    paths = payload.get('paths')
    if not isinstance(paths, dict):
        return
    SPEC_PREFIXES = _as_prefix_tuple(
        paths.get('spec_prefixes'),
        fallback=_DEFAULT_SPEC_PREFIXES,
    )
    CODE_PREFIXES = _as_prefix_tuple(
        paths.get('code_prefixes'),
        fallback=_DEFAULT_CODE_PREFIXES,
    )
    IGNORED_PREFIXES = _as_prefix_tuple(
        paths.get('ignored_prefixes'),
        fallback=_DEFAULT_IGNORED_PREFIXES,
    )


# ============================================================================
# Module State
# ============================================================================

SPEC_PREFIXES = tuple(_DEFAULT_SPEC_PREFIXES)
CODE_PREFIXES = tuple(_DEFAULT_CODE_PREFIXES)
IGNORED_PREFIXES = tuple(_DEFAULT_IGNORED_PREFIXES)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=SPEC_DELTAS_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_SPEC_PREFIXES = SPEC_PREFIXES
_DEFAULT_CODE_PREFIXES = CODE_PREFIXES
_DEFAULT_IGNORED_PREFIXES = IGNORED_PREFIXES

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=SPEC_DELTAS_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
