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

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PY36_COMPAT_DEFAULT_BASE',
    'PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS',
    'PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS',
    'PY36_COMPAT_DISALLOWED_METHOD_CALLS',
    'PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS',
    'PY36_COMPAT_EXCLUDE_GLOBS',
    'PY36_COMPAT_EXTRA_ROOTS',
    'PY36_COMPAT_POLICY_DEFAULT_PATH',
    'PY36_COMPAT_POLICY_ENV',
    'PY36_COMPAT_POLICY_PATH',
    'PY36_COMPAT_TYPING_BACKPORT_POLICY',
]

# ============================================================================
# Types and Constants
# ============================================================================

PY36_COMPAT_POLICY_ENV = 'DI_EFFECT_PY36_COMPAT_POLICY_PATH'
PY36_COMPAT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/py36_compat.toml')
PY36_COMPAT_POLICY_PATH = PY36_COMPAT_POLICY_DEFAULT_PATH.as_posix()

PY36_COMPAT_EXTRA_ROOTS = ()  # type: Tuple[str, ...]
PY36_COMPAT_EXCLUDE_GLOBS = ()  # type: Tuple[str, ...]
PY36_COMPAT_DEFAULT_BASE = ''  # type: str
PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS = ()  # type: Tuple[str, ...]
PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS = ()  # type: Tuple[Tuple[str, str], ...]
PY36_COMPAT_DISALLOWED_METHOD_CALLS = ()  # type: Tuple[Tuple[str, str], ...]
PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS = ()  # type: Tuple[Tuple[str, str], ...]


@frozen
class _Py36CompatTypingBackportPolicy:
    """Canonical typing-backport governance owned by python-version compatibility policy.

    Attributes:
        canonical_module (str): Canonical runtime module used for typing backports.
        disallowed_stdlib_symbols (Tuple[str, ...]): Stdlib typing symbols that must route through
            the canonical backport surface.
        required_dependency (str): Runtime dependency that must be present for the backport module.
    """

    canonical_module: str
    disallowed_stdlib_symbols: Tuple[str, ...]
    required_dependency: str


PY36_COMPAT_TYPING_BACKPORT_POLICY = _Py36CompatTypingBackportPolicy('', (), '')  # type: _Py36CompatTypingBackportPolicy


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(raw: object, *, field: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    return raw.strip()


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


def _apply_payload(payload: dict) -> None:
    global PY36_COMPAT_EXTRA_ROOTS  # noqa: PLW0603
    global PY36_COMPAT_EXCLUDE_GLOBS  # noqa: PLW0603
    global PY36_COMPAT_DEFAULT_BASE  # noqa: PLW0603
    global PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS  # noqa: PLW0603
    global PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS  # noqa: PLW0603
    global PY36_COMPAT_DISALLOWED_METHOD_CALLS  # noqa: PLW0603
    global PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS  # noqa: PLW0603
    global PY36_COMPAT_TYPING_BACKPORT_POLICY  # noqa: PLW0603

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

    rules = payload['rules']
    PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS = _as_string_tuple(
        rules['disallowed_annotation_generics']
    )

    typing_backports = payload.get('typing_backports', {})
    if not isinstance(typing_backports, dict):
        raise TypeError(f'Expected typing_backports table, got {type(typing_backports).__name__}')
    PY36_COMPAT_TYPING_BACKPORT_POLICY = _Py36CompatTypingBackportPolicy(
        canonical_module=_as_string(
            typing_backports.get('canonical_module', ''),
            field='typing_backports.canonical_module',
        ),
        required_dependency=_as_string(
            typing_backports.get('required_dependency', ''),
            field='typing_backports.required_dependency',
        ),
        disallowed_stdlib_symbols=_as_string_tuple(
            typing_backports.get('disallowed_stdlib_symbols', [])
        ),
    )

    runtime = payload.get('runtime', {})
    if not isinstance(runtime, dict):
        raise TypeError(f'Expected runtime table, got {type(runtime).__name__}')
    PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS = _as_string_pairs(
        runtime.get('disallowed_function_keyword_calls', {})
    )
    PY36_COMPAT_DISALLOWED_METHOD_CALLS = _as_string_pairs(
        runtime.get('disallowed_method_calls', {})
    )
    PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS = _as_string_pairs(
        runtime.get('disallowed_method_keyword_calls', {})
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PY36_COMPAT_POLICY_ENV,
    default_rel=PY36_COMPAT_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
