"""Doc registry policy helpers.

Responsibility: Load doc registry governance rules from policy TOML.
Usage: Import constants in doc registry checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from re import Pattern
from typing import TYPE_CHECKING
from typing import cast

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    DOC_REGISTRY_DEFAULT_ROOT: str
    DOC_REGISTRY_DEFAULT_REGISTRY: str
    DOC_REGISTRY_DOC_ID_PATTERN: str
    DOC_REGISTRY_DOC_ID_RE: Pattern[str]
    DOC_REGISTRY_ALLOWED_STATUS: tuple[str, ...]
    DOC_REGISTRY_DOMAIN_MAP_COLS: int
    DOC_REGISTRY_REGISTRY_COLS: int
    DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS: tuple[str, ...]
    DOC_REGISTRY_DEFAULT_DOMAIN_MAP: tuple[tuple[str, str], ...]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_REGISTRY_POLICY_ENV = 'DI_EFFECT_DOC_REGISTRY_POLICY_PATH'
DOC_REGISTRY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_registry.toml')
DOC_REGISTRY_POLICY_PATH = DOC_REGISTRY_POLICY_DEFAULT_PATH.as_posix()
_DOC_REGISTRY_PATH_BINDINGS = (
    ('DOC_REGISTRY_DEFAULT_ROOT', 'root'),
    ('DOC_REGISTRY_DEFAULT_REGISTRY', 'registry'),
)
_VALIDATION_STRING_BINDINGS = (('DOC_REGISTRY_DOC_ID_PATTERN', 'doc_id_pattern'),)
_VALIDATION_STATUS_BINDINGS = (('DOC_REGISTRY_ALLOWED_STATUS', 'allowed_statuses'),)
_VALIDATION_INT_BINDINGS = (
    ('DOC_REGISTRY_DOMAIN_MAP_COLS', 'domain_map_cols', 1),
    ('DOC_REGISTRY_REGISTRY_COLS', 'registry_cols', 1),
)
_VALIDATION_PATH_TUPLE_BINDINGS = (('DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS', 'coverage_exclude_dirs'),)
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'DOC_REGISTRY_DEFAULT_ROOT',
    'DOC_REGISTRY_DEFAULT_REGISTRY',
    'DOC_REGISTRY_DOC_ID_PATTERN',
    'DOC_REGISTRY_DOC_ID_RE',
    'DOC_REGISTRY_ALLOWED_STATUS',
    'DOC_REGISTRY_DOMAIN_MAP_COLS',
    'DOC_REGISTRY_REGISTRY_COLS',
    'DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS',
    'DOC_REGISTRY_DEFAULT_DOMAIN_MAP',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_domain_map(raw: object) -> tuple[tuple[str, str], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        item_payload = mapping_or_empty(item)
        if not item_payload:
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        prefix = item_payload.get('prefix')
        if not isinstance(prefix, str):
            raise TypeError('domain_map rows require prefix:str and code:str')
        rows.append(
            (
                normalize_rel_path(prefix),
                require_string(item_payload.get('code'), field='domain_map.fallback.code'),
            )
        )
    return tuple(rows)


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    module_globals = namespace
    defaults = mapping_or_empty(payload.get('defaults'))
    bind_path_fields(
        module_globals,
        defaults,
        section='defaults',
        bindings=_DOC_REGISTRY_PATH_BINDINGS,
    )

    validation = mapping_or_empty(payload.get('validation'))
    bind_string_fields(
        module_globals,
        validation,
        section='validation',
        bindings=_VALIDATION_STRING_BINDINGS,
    )
    bind_string_tuple_fields(
        module_globals,
        validation,
        section='validation',
        bindings=_VALIDATION_STATUS_BINDINGS,
    )
    bind_int_fields(
        module_globals,
        validation,
        section='validation',
        bindings=_VALIDATION_INT_BINDINGS,
    )
    bind_path_tuple_fields(
        module_globals,
        validation,
        section='validation',
        bindings=_VALIDATION_PATH_TUPLE_BINDINGS,
    )

    domain_map = mapping_or_empty(payload.get('domain_map'))
    module_globals['DOC_REGISTRY_DEFAULT_DOMAIN_MAP'] = _parse_domain_map(
        domain_map.get('fallback')
    )

    module_globals['DOC_REGISTRY_DOC_ID_RE'] = re.compile(
        cast('str', module_globals['DOC_REGISTRY_DOC_ID_PATTERN'])
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=DOC_REGISTRY_POLICY_ENV,
    default_rel=DOC_REGISTRY_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
