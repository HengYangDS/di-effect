"""Spec deltas policy helpers.

Responsibility: Load spec/code/ignore path prefix rules from policy TOML.
Usage: Import constants in spec delta checks.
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

SPEC_PREFIXES = ()  # type: Tuple[str, ...]
CODE_PREFIXES = ()  # type: Tuple[str, ...]
IGNORED_PREFIXES = ()  # type: Tuple[str, ...]

# ============================================================================
# Private Helpers
# ============================================================================


def _as_prefix_tuple(raw: object) -> Tuple[str, ...]:
    """Convert a raw list into normalized prefix tuple.

    Args:
        raw (object): Candidate list value.

    Returns:
        Tuple[str, ...]: Normalized prefix tuple.

    Raises:
        TypeError: Raised when the payload is not a list of strings.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item).strip()
        if token and not token.endswith('/'):
            token = token + '/'
        if token:
            values.append(token)
    return tuple(values)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global SPEC_PREFIXES  # noqa: PLW0603
    global CODE_PREFIXES  # noqa: PLW0603
    global IGNORED_PREFIXES  # noqa: PLW0603

    paths = payload['paths']
    SPEC_PREFIXES = _as_prefix_tuple(
        paths['spec_prefixes'],
    )
    CODE_PREFIXES = _as_prefix_tuple(
        paths['code_prefixes'],
    )
    IGNORED_PREFIXES = _as_prefix_tuple(
        paths['ignored_prefixes'],
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=SPEC_DELTAS_POLICY_ENV,
    default_rel=SPEC_DELTAS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
