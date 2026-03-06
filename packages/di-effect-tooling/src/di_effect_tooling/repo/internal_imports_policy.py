"""Internal imports policy helpers.

Responsibility: Load internal-import and layering governance rules from policy TOML.
Usage: Import constants in internal import checks.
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
    'INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES',
    'INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES',
    'INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES',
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
    global INTERNAL_IMPORTS_SCAN_ROOTS  # noqa: PLW0603
    global INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES  # noqa: PLW0603
    global INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES  # noqa: PLW0603
    global INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES  # noqa: PLW0603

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


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=INTERNAL_IMPORTS_POLICY_ENV,
    default_rel=INTERNAL_IMPORTS_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
