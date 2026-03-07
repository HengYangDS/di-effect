"""Internal imports policy helpers.

Responsibility: Load internal-import and layering governance rules from policy TOML.
Usage: Import constants in internal import checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'INTERNAL_IMPORTS_ALLOWED_LAYER_IMPORTS',
    'INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES',
    'INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES',
    'INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES',
    'INTERNAL_IMPORTS_LAYER_MATRIX_ENABLED',
    'INTERNAL_IMPORTS_PACKAGE_LAYERS',
    'INTERNAL_IMPORTS_PATH_LAYERS',
    'INTERNAL_IMPORTS_PATH_ALLOWED_PACKAGES',
    'INTERNAL_IMPORTS_POLICY_DEFAULT_PATH',
    'INTERNAL_IMPORTS_POLICY_ENV',
    'INTERNAL_IMPORTS_POLICY_PATH',
    'INTERNAL_IMPORTS_SCAN_ROOTS',
]

# ============================================================================
# Types and Constants
# ============================================================================

INTERNAL_IMPORTS_POLICY_ENV = 'DI_EFFECT_INTERNAL_IMPORTS_POLICY_PATH'
INTERNAL_IMPORTS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/internal_imports.toml')
INTERNAL_IMPORTS_POLICY_PATH = INTERNAL_IMPORTS_POLICY_DEFAULT_PATH.as_posix()
INTERNAL_IMPORTS_SCAN_ROOTS: Tuple[str, ...] = ()
INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES: Tuple[str, ...] = ()
INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES: Tuple[str, ...] = ()
INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES = frozenset()
INTERNAL_IMPORTS_LAYER_MATRIX_ENABLED = False
INTERNAL_IMPORTS_PACKAGE_LAYERS: Dict[str, str] = {}
INTERNAL_IMPORTS_PATH_LAYERS: Dict[str, str] = {}
INTERNAL_IMPORTS_ALLOWED_LAYER_IMPORTS: Dict[str, Tuple[str, ...]] = {}
INTERNAL_IMPORTS_PATH_ALLOWED_PACKAGES: Dict[str, Tuple[str, ...]] = {}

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


def _normalize_path_prefix(value: str) -> str:
    token = normalize_rel_path(value)
    if not token:
        return ''
    if not token.endswith('/'):
        token += '/'
    return token


def _parse_layer_rows(
    raw: object,
    *,
    key_name: str,
    value_name: str,
    normalize_key_paths: bool = False,
) -> Dict[str, str]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    parsed: Dict[str, str] = {}
    for row in raw:
        if not isinstance(row, dict):
            raise TypeError(f'Expected list[dict], got {type(row).__name__}')
        key = row.get(key_name)
        value = row.get(value_name)
        if not isinstance(key, str) or not isinstance(value, str):
            raise TypeError(f'Rows require {key_name}:str and {value_name}:str')
        normalized_key = _normalize_path_prefix(key) if normalize_key_paths else key.strip()
        normalized_value = value.strip()
        if not normalized_key or not normalized_value:
            raise ValueError(f'Rows require non-empty {key_name}/{value_name}')
        parsed[normalized_key] = normalized_value
    return parsed


def _parse_allowed_layer_imports(raw: object) -> Dict[str, Tuple[str, ...]]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    parsed: Dict[str, Tuple[str, ...]] = {}
    for row in raw:
        if not isinstance(row, dict):
            raise TypeError(f'Expected list[dict], got {type(row).__name__}')
        source = row.get('source_layer')
        targets = row.get('target_layers')
        if not isinstance(source, str):
            raise TypeError('allowed_layer_imports rows require source_layer:str')
        source_layer = source.strip()
        if not source_layer:
            raise ValueError('allowed_layer_imports source_layer must be non-empty')
        parsed[source_layer] = _as_string_tuple(targets)
    return parsed


def _parse_path_allowed_packages(raw: object) -> Dict[str, Tuple[str, ...]]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    parsed: Dict[str, Tuple[str, ...]] = {}
    for row in raw:
        if not isinstance(row, dict):
            raise TypeError(f'Expected list[dict], got {type(row).__name__}')
        path_prefix = row.get('path_prefix')
        target_packages = row.get('packages')
        if target_packages is None:
            target_packages = row.get('target_packages')
        if not isinstance(path_prefix, str):
            raise TypeError('path_allowed_packages rows require path_prefix:str')
        prefix = _normalize_path_prefix(path_prefix)
        if not prefix:
            raise ValueError('path_allowed_packages path_prefix must be non-empty')
        parsed[prefix] = _as_string_tuple(target_packages)
    return parsed


def _apply_payload(payload: dict) -> bool:
    global INTERNAL_IMPORTS_SCAN_ROOTS  # noqa: PLW0603
    global INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES  # noqa: PLW0603
    global INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES  # noqa: PLW0603
    global INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES  # noqa: PLW0603
    global INTERNAL_IMPORTS_LAYER_MATRIX_ENABLED  # noqa: PLW0603
    global INTERNAL_IMPORTS_PACKAGE_LAYERS  # noqa: PLW0603
    global INTERNAL_IMPORTS_PATH_LAYERS  # noqa: PLW0603
    global INTERNAL_IMPORTS_ALLOWED_LAYER_IMPORTS  # noqa: PLW0603
    global INTERNAL_IMPORTS_PATH_ALLOWED_PACKAGES  # noqa: PLW0603

    scan = payload['scan']
    INTERNAL_IMPORTS_SCAN_ROOTS = _as_string_tuple(
        scan['roots'],
        normalize_paths=True,
    )
    INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES = _as_string_tuple(
        scan['layering_exempt_path_prefixes'],
        normalize_paths=True,
    )

    rules = payload['rules']
    INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES = _as_string_tuple(
        rules['layer4_internal_prefixes'],
    )
    INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES = frozenset(
        _as_string_tuple(rules['forbidden_core_primitive_class_names'])
    )

    layers = payload['layers']
    INTERNAL_IMPORTS_LAYER_MATRIX_ENABLED = bool(layers['enabled'])
    INTERNAL_IMPORTS_PACKAGE_LAYERS = _parse_layer_rows(
        layers['package_layers'],
        key_name='package',
        value_name='layer',
    )
    INTERNAL_IMPORTS_PATH_LAYERS = _parse_layer_rows(
        layers['path_layers'],
        key_name='path_prefix',
        value_name='layer',
        normalize_key_paths=True,
    )
    INTERNAL_IMPORTS_ALLOWED_LAYER_IMPORTS = _parse_allowed_layer_imports(
        layers['allowed_layer_imports']
    )
    INTERNAL_IMPORTS_PATH_ALLOWED_PACKAGES = _parse_path_allowed_packages(
        layers.get('path_allowed_packages', [])
    )
    return True


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=INTERNAL_IMPORTS_POLICY_ENV,
    default_rel=INTERNAL_IMPORTS_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
