"""Import boundary contract policy helpers.

Responsibility: Load typed import-boundary contracts for non-package source scopes.
Usage: Import constants in import-boundary checks.
Boundary: Parse policy file with strict validation and RepoOS cross-checks.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.repo_ontology.api import load_repo_ontology_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX',
    'IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX',
    'IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH',
    'IMPORT_BOUNDARY_CONTRACTS_POLICY_ENV',
    'IMPORT_BOUNDARY_CONTRACTS_POLICY_PATH',
    'IMPORT_BOUNDARY_CONTRACTS_TARGET_ASSET_KIND',
    'IMPORT_BOUNDARY_CONTRACTS_TARGET_SURFACE_ROLE',
    'IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES',
    'IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES',
    'IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES',
    'IMPORT_BOUNDARY_SCAN_ROOTS',
    'IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS',
    'ImportBoundarySourceScopeContract',
]

# ============================================================================
# Types and Constants
# ============================================================================

IMPORT_BOUNDARY_CONTRACTS_POLICY_ENV = 'DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_PATH'
_IMPORT_BOUNDARY_LEGACY_ENV = 'DI_EFFECT_INTERNAL_IMPORTS_POLICY_PATH'
IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/import_boundary_contracts.toml'
)
IMPORT_BOUNDARY_CONTRACTS_POLICY_PATH = IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH.as_posix()

IMPORT_BOUNDARY_SCAN_ROOTS: object
IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES: object
IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES: object
IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES: object
IMPORT_BOUNDARY_CONTRACTS_TARGET_ASSET_KIND: object
IMPORT_BOUNDARY_CONTRACTS_TARGET_SURFACE_ROLE: object
IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS: object
IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX: object
IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX: object


@frozen
class ImportBoundarySourceScopeContract:
    """One canonical non-package source scope row.

    Attributes:
        source_scope_id (str): Stored source scope id.
        source_asset_kind (str): Stored source asset kind.
        source_surface_role (str): Stored source surface role.
        path_prefix (str): Stored path prefix.
        allowed_target_ids (Tuple[str, ...]): Stored allowed target ids.
    """

    source_scope_id: str
    source_asset_kind: str
    source_surface_role: str
    path_prefix: str
    allowed_target_ids: Tuple[str, ...]


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(raw: object, *, field: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    value = raw.strip()
    if not value:
        raise ValueError(f'{field} must be non-empty')
    return value


def _as_string_tuple(raw: object, *, field: str, normalize_paths: bool = False) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {field} list[str], got {type(item).__name__}')
        value = normalize_rel_path(item) if normalize_paths else item.strip()
        if value:
            values.append(value)
    return tuple(values)


def _normalize_path_prefix(value: str) -> str:
    token = normalize_rel_path(value)
    if not token:
        return ''
    if not token.endswith('/'):
        token += '/'
    return token


def _repo_ontology_indexes() -> Tuple[Dict[str, str], Dict[str, Set[str]]]:
    ontology = load_repo_ontology_strict()
    asset_kind_prefixes = {}
    role_asset_kinds: Dict[str, Set[str]] = {}
    for asset_kind in ontology.asset_kinds:
        asset_kind_prefixes[asset_kind.name] = asset_kind.id_prefix
    for surface in ontology.surface_roles:
        role_asset_kinds.setdefault(surface.role, set()).add(surface.primary_asset_kind)
    return asset_kind_prefixes, role_asset_kinds


def _validate_repo_contract_binding(
    *,
    asset_kind: str,
    surface_role: str,
    asset_kind_prefixes: Dict[str, str],
    role_asset_kinds: Dict[str, Set[str]],
    asset_field: str,
    role_field: str,
) -> str:
    prefix = asset_kind_prefixes.get(asset_kind)
    if prefix is None:
        raise ValueError(f'{asset_field} uses unknown RepoOS asset kind {asset_kind!r}')
    supported_asset_kinds = role_asset_kinds.get(surface_role, set())
    if asset_kind not in supported_asset_kinds:
        raise ValueError(
            f'{role_field} must resolve to a RepoOS surface role for asset kind {asset_kind!r}'
        )
    return prefix


def _validate_prefixed_id(raw: str, *, prefix: str, field: str) -> str:
    value = _as_string(raw, field=field)
    expected_prefix = prefix + ':'
    if not value.startswith(expected_prefix):
        raise ValueError(f'{field} must start with {expected_prefix!r}')
    return value


def _name_from_asset_id(asset_id: str, *, prefix: str, field: str) -> str:
    token = _validate_prefixed_id(asset_id, prefix=prefix, field=field)
    return token.split(':', 1)[1]


def _parse_source_scope_rows(
    raw: object,
    *,
    target_prefix: str,
    asset_kind_prefixes: Dict[str, str],
    role_asset_kinds: Dict[str, Set[str]],
) -> Tuple[ImportBoundarySourceScopeContract, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected source_scope list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected source_scope list[dict], got {type(item).__name__}')
        item_dict = cast(Dict[str, object], item)
        source_asset_kind = _as_string(
            item_dict['source_asset_kind'],
            field='source_scope.source_asset_kind',
        )
        source_surface_role = _as_string(
            item_dict['source_surface_role'],
            field='source_scope.source_surface_role',
        )
        source_prefix = _validate_repo_contract_binding(
            asset_kind=source_asset_kind,
            surface_role=source_surface_role,
            asset_kind_prefixes=asset_kind_prefixes,
            role_asset_kinds=role_asset_kinds,
            asset_field='source_scope.source_asset_kind',
            role_field='source_scope.source_surface_role',
        )
        source_scope_id = _validate_prefixed_id(
            _as_string(item_dict['source_scope_id'], field='source_scope.source_scope_id'),
            prefix=source_prefix,
            field='source_scope.source_scope_id',
        )
        path_prefix = _normalize_path_prefix(
            _as_string(item_dict['path_prefix'], field='source_scope.path_prefix')
        )
        if not path_prefix:
            raise ValueError('source_scope.path_prefix must be non-empty')
        allowed_target_ids = tuple(
            _validate_prefixed_id(
                target_id,
                prefix=target_prefix,
                field='source_scope.allowed_target_ids',
            )
            for target_id in _as_string_tuple(
                item_dict['allowed_target_ids'],
                field='source_scope.allowed_target_ids',
            )
        )
        rows.append(
            ImportBoundarySourceScopeContract(
                source_scope_id=source_scope_id,
                source_asset_kind=source_asset_kind,
                source_surface_role=source_surface_role,
                path_prefix=path_prefix,
                allowed_target_ids=allowed_target_ids,
            )
        )
    row_tuple = tuple(rows)
    _validate_unique_rows(row_tuple)
    return row_tuple


def _validate_unique_rows(rows: Tuple[ImportBoundarySourceScopeContract, ...]) -> None:
    seen_scope_ids = set()
    seen_path_prefixes = set()
    for row in rows:
        if row.source_scope_id in seen_scope_ids:
            raise ValueError(f'duplicate source_scope_id {row.source_scope_id!r}')
        if row.path_prefix in seen_path_prefixes:
            raise ValueError(f'duplicate path_prefix {row.path_prefix!r}')
        seen_scope_ids.add(row.source_scope_id)
        seen_path_prefixes.add(row.path_prefix)


def _load_policy_payload() -> Dict[str, object]:
    env_key = IMPORT_BOUNDARY_CONTRACTS_POLICY_ENV
    if (
        not os.environ.get(env_key, '').strip()
        and os.environ.get(_IMPORT_BOUNDARY_LEGACY_ENV, '').strip()
    ):
        env_key = _IMPORT_BOUNDARY_LEGACY_ENV
    return load_toml_policy_strict(
        env_key=env_key,
        default_rel=IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH,
    )


def _apply_payload(payload: Dict[str, object]) -> None:
    global IMPORT_BOUNDARY_SCAN_ROOTS  # noqa: PLW0603
    global IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES  # noqa: PLW0603
    global IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES  # noqa: PLW0603
    global IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES  # noqa: PLW0603
    global IMPORT_BOUNDARY_CONTRACTS_TARGET_ASSET_KIND  # noqa: PLW0603
    global IMPORT_BOUNDARY_CONTRACTS_TARGET_SURFACE_ROLE  # noqa: PLW0603
    global IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS  # noqa: PLW0603
    global IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX  # noqa: PLW0603
    global IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX  # noqa: PLW0603

    asset_kind_prefixes, role_asset_kinds = _repo_ontology_indexes()

    scan = cast(Dict[str, object], payload['scan'])
    rules = cast(Dict[str, object], payload['rules'])
    contracts = cast(Dict[str, object], payload['contracts'])

    target_asset_kind = _as_string(
        contracts['target_asset_kind'],
        field='contracts.target_asset_kind',
    )
    target_surface_role = _as_string(
        contracts['target_surface_role'],
        field='contracts.target_surface_role',
    )
    target_prefix = _validate_repo_contract_binding(
        asset_kind=target_asset_kind,
        surface_role=target_surface_role,
        asset_kind_prefixes=asset_kind_prefixes,
        role_asset_kinds=role_asset_kinds,
        asset_field='contracts.target_asset_kind',
        role_field='contracts.target_surface_role',
    )

    rows = _parse_source_scope_rows(
        payload['source_scope'],
        target_prefix=target_prefix,
        asset_kind_prefixes=asset_kind_prefixes,
        role_asset_kinds=role_asset_kinds,
    )

    IMPORT_BOUNDARY_SCAN_ROOTS = _as_string_tuple(
        scan['roots'],
        field='scan.roots',
        normalize_paths=True,
    )
    IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES = _as_string_tuple(
        scan['internal_module_exempt_path_prefixes'],
        field='scan.internal_module_exempt_path_prefixes',
        normalize_paths=True,
    )
    IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES = _as_string_tuple(
        rules['forbidden_internal_module_prefixes'],
        field='rules.forbidden_internal_module_prefixes',
    )
    IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES = frozenset(
        _as_string_tuple(
            rules['forbidden_core_primitive_class_names'],
            field='rules.forbidden_core_primitive_class_names',
        )
    )
    IMPORT_BOUNDARY_CONTRACTS_TARGET_ASSET_KIND = target_asset_kind
    IMPORT_BOUNDARY_CONTRACTS_TARGET_SURFACE_ROLE = target_surface_role
    IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS = rows
    IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX = {
        row.path_prefix: row.allowed_target_ids for row in rows
    }
    IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX = {
        row.path_prefix: tuple(
            _name_from_asset_id(
                target_id,
                prefix=target_prefix,
                field='source_scope.allowed_target_ids',
            )
            for target_id in row.allowed_target_ids
        )
        for row in rows
    }


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = _load_policy_payload()
if True:
    _apply_payload(_POLICY_PAYLOAD)
