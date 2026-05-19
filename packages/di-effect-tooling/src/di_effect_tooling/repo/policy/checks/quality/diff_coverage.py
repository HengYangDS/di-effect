"""Diff coverage policy helpers.

Responsibility: Load diff coverage defaults and ignore prefixes from policy TOML.
Usage: Import constants in diff coverage checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_bool_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_float_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    DIFF_COVERAGE_DEFAULT_COVERAGE_JSON: str
    DIFF_COVERAGE_DEFAULT_HEAD: str
    DIFF_COVERAGE_DEFAULT_FAIL_UNDER: float
    DIFF_COVERAGE_DEFAULT_SHOW_MISSING: bool
    DIFF_COVERAGE_IGNORED_PREFIXES: tuple[str, ...]

# ============================================================================
# Types and Constants
# ============================================================================

DIFF_COVERAGE_POLICY_ENV = 'DI_EFFECT_DIFF_COVERAGE_POLICY_PATH'
DIFF_COVERAGE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/diff_coverage.toml')
DIFF_COVERAGE_POLICY_PATH = DIFF_COVERAGE_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'DIFF_COVERAGE_DEFAULT_COVERAGE_JSON',
    'DIFF_COVERAGE_DEFAULT_HEAD',
    'DIFF_COVERAGE_DEFAULT_FAIL_UNDER',
    'DIFF_COVERAGE_DEFAULT_SHOW_MISSING',
    'DIFF_COVERAGE_IGNORED_PREFIXES',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(raw: object) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected str, got {type(raw).__name__}')
    return raw.strip()


def _as_prefix_tuple(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')

    values = []
    for prefix in require_string_tuple(
        raw,
        field='coverage.ignored_prefixes',
        normalize_paths=True,
    ):
        normalized = prefix
        if normalized and not normalized.endswith('/'):
            normalized = normalized + '/'
        if normalized:
            values.append(normalized)
    return tuple(values)


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    module_globals = namespace
    defaults = payload['defaults']
    module_globals['DIFF_COVERAGE_DEFAULT_COVERAGE_JSON'] = _as_string(defaults['coverage_json'])
    module_globals['DIFF_COVERAGE_DEFAULT_HEAD'] = _as_string(defaults['head'])
    bind_float_fields(
        module_globals,
        defaults,
        section='defaults',
        bindings=(('DIFF_COVERAGE_DEFAULT_FAIL_UNDER', 'fail_under', None, None),),
    )
    bind_bool_fields(
        module_globals,
        defaults,
        section='defaults',
        bindings=(('DIFF_COVERAGE_DEFAULT_SHOW_MISSING', 'show_missing'),),
    )

    coverage = payload['coverage']
    module_globals['DIFF_COVERAGE_IGNORED_PREFIXES'] = _as_prefix_tuple(
        coverage['ignored_prefixes']
    )


# ============================================================================
# Module State
# ============================================================================

_default_policy_values = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=DIFF_COVERAGE_POLICY_ENV,
    default_rel=DIFF_COVERAGE_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
