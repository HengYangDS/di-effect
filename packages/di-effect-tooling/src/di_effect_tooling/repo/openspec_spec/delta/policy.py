"""Spec deltas policy helpers.

Responsibility: Load spec/code/ignore path prefix rules from policy TOML.
Usage: Import constants in spec delta checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    SPEC_PREFIXES: tuple[str, ...]
    CODE_PREFIXES: tuple[str, ...]
    IGNORED_PREFIXES: tuple[str, ...]

# ============================================================================
# Types and Constants
# ============================================================================

SPEC_DELTAS_POLICY_ENV = 'DI_EFFECT_SPEC_DELTAS_POLICY_PATH'
SPEC_DELTAS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/spec_deltas.toml')
SPEC_DELTAS_POLICY_PATH = SPEC_DELTAS_POLICY_DEFAULT_PATH.as_posix()
_PREFIX_BINDINGS = (
    ('SPEC_PREFIXES', 'spec_prefixes'),
    ('CODE_PREFIXES', 'code_prefixes'),
    ('IGNORED_PREFIXES', 'ignored_prefixes'),
)
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'SPEC_PREFIXES',
    'CODE_PREFIXES',
    'IGNORED_PREFIXES',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_prefix_tuple(raw: object) -> tuple[str, ...]:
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


def _bind_prefix_tuple_fields(
    namespace: dict,
    table: dict,
    *,
    bindings: tuple[tuple[str, str], ...],
) -> None:
    for target_name, key in bindings:
        namespace[target_name] = _as_prefix_tuple(table[key])


def _apply_payload(namespace: dict, payload: dict) -> None:
    _bind_prefix_tuple_fields(
        namespace,
        payload['paths'],
        bindings=_PREFIX_BINDINGS,
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=SPEC_DELTAS_POLICY_ENV,
    default_rel=SPEC_DELTAS_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
