"""Python 3.6 compatibility policy helpers.

Responsibility: Load Python 3.6 compatibility scan defaults from policy TOML.
Usage: Import constants in py36 compatibility checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import Dict
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

PY36_COMPAT_POLICY_ENV = 'DI_EFFECT_PY36_COMPAT_POLICY_PATH'
PY36_COMPAT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/py36_compat.toml')
PY36_COMPAT_POLICY_PATH = PY36_COMPAT_POLICY_DEFAULT_PATH.as_posix()

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'PY36_COMPAT_EXTRA_ROOTS',
    'PY36_COMPAT_EXCLUDE_GLOBS',
    'PY36_COMPAT_DEFAULT_BASE',
    'PY36_COMPAT_DISALLOWED_ANNOTATION_TARGETS',
    'PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS',
    'PY36_COMPAT_DISALLOWED_FUNCTION_CALLS',
    'PY36_COMPAT_ALLOWED_FUNCTION_CALL_PATHS',
    'PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS',
    'PY36_COMPAT_DISALLOWED_METHOD_CALLS',
    'PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS',
    'PY36_COMPAT_TYPING_BACKPORT_POLICY',
)

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _Py36CompatTypingBackportPolicy:
    canonical_module: str
    disallowed_stdlib_symbols: Tuple[str, ...]
    required_dependency: str


if TYPE_CHECKING:
    PY36_COMPAT_EXTRA_ROOTS: Tuple[str, ...]
    PY36_COMPAT_EXCLUDE_GLOBS: Tuple[str, ...]
    PY36_COMPAT_DEFAULT_BASE: str
    PY36_COMPAT_DISALLOWED_ANNOTATION_TARGETS: Tuple[str, ...]
    PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS: Tuple[str, ...]
    PY36_COMPAT_DISALLOWED_FUNCTION_CALLS: Tuple[Tuple[str, str], ...]
    PY36_COMPAT_ALLOWED_FUNCTION_CALL_PATHS: Tuple[Tuple[str, Tuple[str, ...]], ...]
    PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS: Tuple[Tuple[str, str], ...]
    PY36_COMPAT_DISALLOWED_METHOD_CALLS: Tuple[Tuple[str, str], ...]
    PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS: Tuple[Tuple[str, str], ...]
    PY36_COMPAT_TYPING_BACKPORT_POLICY: _Py36CompatTypingBackportPolicy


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


def _as_string_tuple_pairs(raw: object) -> Tuple[Tuple[str, Tuple[str, ...]], ...]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected dict[str, list[str]], got {type(raw).__name__}')
    values = []
    for raw_key, raw_value in raw.items():
        if not isinstance(raw_key, str):
            raise TypeError(f'Expected str key, got {type(raw_key).__name__}')
        key = raw_key.strip()
        items = require_string_tuple(
            raw_value,
            field=f'runtime.allowed_function_call_paths.{key}',
            normalize_paths=True,
        )
        if key and items:
            values.append((key, items))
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
    module_globals['PY36_COMPAT_DISALLOWED_ANNOTATION_TARGETS'] = require_string_tuple(
        rules.get('disallowed_annotation_targets', []),
        field='rules.disallowed_annotation_targets',
    )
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
    module_globals['PY36_COMPAT_DISALLOWED_FUNCTION_CALLS'] = _as_string_pairs(
        runtime.get('disallowed_function_calls', {})
    )
    module_globals['PY36_COMPAT_ALLOWED_FUNCTION_CALL_PATHS'] = _as_string_tuple_pairs(
        runtime.get('allowed_function_call_paths', {})
    )
    module_globals['PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS'] = _as_string_pairs(
        runtime.get('disallowed_function_keyword_calls', {})
    )
    module_globals['PY36_COMPAT_DISALLOWED_METHOD_CALLS'] = _as_string_pairs(
        runtime.get('disallowed_method_calls', {})
    )
    module_globals['PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS'] = _as_string_pairs(
        runtime.get('disallowed_method_keyword_calls', {})
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=PY36_COMPAT_POLICY_ENV,
    default_rel=PY36_COMPAT_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
