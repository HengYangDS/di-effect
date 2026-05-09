"""Python 3.6 compatibility policy helpers.

Responsibility: Load Python 3.6 compatibility scan defaults from policy TOML.
Usage: Import constants in py36 compatibility checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

PY36_COMPAT_POLICY_ENV = 'DI_EFFECT_PY36_COMPAT_POLICY_PATH'
PY36_COMPAT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/py36_compat.toml')
PY36_COMPAT_POLICY_PATH = PY36_COMPAT_POLICY_DEFAULT_PATH.as_posix()
PY36_COMPAT_EXTRA_ROOTS: Tuple[str, ...]
PY36_COMPAT_EXCLUDE_GLOBS: Tuple[str, ...]
PY36_COMPAT_DEFAULT_BASE: str
PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS: Tuple[str, ...]
PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS: Tuple[Tuple[str, str], ...]
PY36_COMPAT_DISALLOWED_METHOD_CALLS: Tuple[Tuple[str, str], ...]
PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS: Tuple[Tuple[str, str], ...]
PY36_COMPAT_TYPING_BACKPORT_POLICY: '_Py36CompatTypingBackportPolicy'

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _Py36CompatTypingBackportPolicy:
    """Canonical typing-backport governance owned by python-version compatibility policy."""

    canonical_module: str
    disallowed_stdlib_symbols: Tuple[str, ...]
    required_dependency: str


def _as_string_pairs(raw: object) -> Tuple[Tuple[str, str], ...]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected dict[str, str], got {type(raw).__name__}')
    values = []
    for raw_key, raw_value in raw.items():
        if not isinstance(raw_key, str):
            raise TypeError(f'Expected str key, got {type(raw_key).__name__}')
        if not isinstance(raw_value, str):
            raise TypeError(f'Expected str value, got {type(raw_value).__name__}')
        key = raw_key.strip()
        value = raw_value.strip()
        if key and value:
            values.append((key, value))
    return tuple(values)


def _apply_payload(namespace: Dict[str, object], payload: dict) -> None:
    module_globals = namespace
    scan = payload['scan']
    module_globals['PY36_COMPAT_EXTRA_ROOTS'] = require_string_tuple(
        scan['extra_roots'],
        field='scan.extra_roots',
        normalize_paths=True,
    )
    module_globals['PY36_COMPAT_EXCLUDE_GLOBS'] = require_string_tuple(
        scan['exclude_globs'],
        field='scan.exclude_globs',
        normalize_paths=True,
    )

    diff = payload['diff']
    raw_base = diff['default_base']
    if not isinstance(raw_base, str):
        raise TypeError(f'Expected default_base str, got {type(raw_base).__name__}')
    module_globals['PY36_COMPAT_DEFAULT_BASE'] = raw_base.strip()

    rules = payload['rules']
    module_globals['PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS'] = require_string_tuple(
        rules['disallowed_annotation_generics'],
        field='rules.disallowed_annotation_generics',
    )

    typing_backports = payload.get('typing_backports', {})
    if not isinstance(typing_backports, dict):
        raise TypeError(f'Expected typing_backports table, got {type(typing_backports).__name__}')
    module_globals['PY36_COMPAT_TYPING_BACKPORT_POLICY'] = _Py36CompatTypingBackportPolicy(
        canonical_module=require_string(
            typing_backports.get('canonical_module', ''),
            field='typing_backports.canonical_module',
        ),
        required_dependency=require_string(
            typing_backports.get('required_dependency', ''),
            field='typing_backports.required_dependency',
        ),
        disallowed_stdlib_symbols=require_string_tuple(
            typing_backports.get('disallowed_stdlib_symbols', []),
            field='typing_backports.disallowed_stdlib_symbols',
        ),
    )

    runtime = payload.get('runtime', {})
    if not isinstance(runtime, dict):
        raise TypeError(f'Expected runtime table, got {type(runtime).__name__}')
    module_globals['PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS'] = _as_string_pairs(
        runtime.get('disallowed_function_keyword_calls', {})
    )
    module_globals['PY36_COMPAT_DISALLOWED_METHOD_CALLS'] = _as_string_pairs(
        runtime.get('disallowed_method_calls', {})
    )
    module_globals['PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS'] = _as_string_pairs(
        runtime.get('disallowed_method_keyword_calls', {})
    )


def _load_default_policy_values() -> Dict[str, object]:
    values: Dict[str, object] = {}
    _apply_payload(
        values,
        load_toml_policy_strict(
            env_key=PY36_COMPAT_POLICY_ENV,
            default_rel=PY36_COMPAT_POLICY_DEFAULT_PATH,
        ),
    )
    return values


# ============================================================================
# Module State
# ============================================================================

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'PY36_COMPAT_EXTRA_ROOTS',
    'PY36_COMPAT_EXCLUDE_GLOBS',
    'PY36_COMPAT_DEFAULT_BASE',
    'PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS',
    'PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS',
    'PY36_COMPAT_DISALLOWED_METHOD_CALLS',
    'PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS',
    'PY36_COMPAT_TYPING_BACKPORT_POLICY',
)
_BOUND_POLICY_VALUES = bind_lazy_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    values_loader=_load_default_policy_values,
)
