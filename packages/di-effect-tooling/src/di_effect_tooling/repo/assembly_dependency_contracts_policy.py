"""Assembly dependency contract policy helpers.

Responsibility: Load RepoOS-native assembly dependency contracts from policy TOML.
Usage: Import constants in assembly dependency checks.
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
from di_effect_tooling.repo.repo_ontology import load_repo_ontology_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES',
    'ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS',
    'ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH',
    'ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_ENV',
    'ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_PATH',
    'ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_ASSET_KIND',
    'ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_SURFACE_ROLE',
    'ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_ASSET_KIND',
    'ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_SURFACE_ROLE',
    'ASSEMBLY_DEPENDENCY_CONTRACT_ROWS',
    'AssemblyDependencyContract',
]

# ============================================================================
# Types and Constants
# ============================================================================

ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_ENV = 'DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH'
_ASSEMBLY_DEPENDENCY_LEGACY_ENV = 'DI_EFFECT_TIER_DEPENDENCIES_POLICY_PATH'
ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/assembly_dependency_contracts.toml'
)
ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_PATH = (
    ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH.as_posix()
)

ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_ASSET_KIND: object
ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_SURFACE_ROLE: object
ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_ASSET_KIND: object
ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_SURFACE_ROLE: object
ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS: object
ASSEMBLY_DEPENDENCY_CONTRACT_ROWS: object
ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES: object


@frozen
class AssemblyDependencyContract:
    """One canonical assembly dependency contract row.

    Attributes:
        assembly_id (str): Stored assembly id.
        assembly (str): Stored assembly.
        allowed_dependency_ids (Tuple[str, ...]): Stored allowed dependency ids.
    """

    assembly_id: str
    assembly: str
    allowed_dependency_ids: Tuple[str, ...]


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


def _as_string_tuple(raw: object, *, field: str) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {field} list[str], got {type(item).__name__}')
        value = item.strip()
        if value:
            values.append(value)
    return tuple(values)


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


def _parse_contract_rows(
    raw: object,
    *,
    source_prefix: str,
    target_prefix: str,
) -> Tuple[AssemblyDependencyContract, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected assembly list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected assembly list[dict], got {type(item).__name__}')
        item_dict = cast(Dict[str, object], item)
        assembly_id = _validate_prefixed_id(
            _as_string(item_dict['assembly_id'], field='assembly.assembly_id'),
            prefix=source_prefix,
            field='assembly.assembly_id',
        )
        assembly = _as_string(item_dict['assembly'], field='assembly.assembly')
        expected_id = '{0}:{1}'.format(source_prefix, assembly)
        if assembly_id != expected_id:
            raise ValueError(
                f'assembly.assembly_id must equal {expected_id!r} for assembly {assembly!r}'
            )
        allowed_dependency_ids = []
        for dep_id in _as_string_tuple(
            item_dict['allowed_dependency_ids'],
            field='assembly.allowed_dependency_ids',
        ):
            allowed_dependency_ids.append(
                _validate_prefixed_id(
                    dep_id,
                    prefix=target_prefix,
                    field='assembly.allowed_dependency_ids',
                )
            )
        rows.append(
            AssemblyDependencyContract(
                assembly_id=assembly_id,
                assembly=assembly,
                allowed_dependency_ids=tuple(allowed_dependency_ids),
            )
        )
    row_tuple = tuple(rows)
    _validate_unique_rows(row_tuple)
    _validate_row_targets(row_tuple)
    return row_tuple


def _validate_unique_rows(rows: Tuple[AssemblyDependencyContract, ...]) -> None:
    seen_ids = set()
    seen_names = set()
    for row in rows:
        if row.assembly_id in seen_ids:
            raise ValueError(f'duplicate assembly_id {row.assembly_id!r}')
        if row.assembly in seen_names:
            raise ValueError(f'duplicate assembly {row.assembly!r}')
        seen_ids.add(row.assembly_id)
        seen_names.add(row.assembly)


def _validate_row_targets(rows: Tuple[AssemblyDependencyContract, ...]) -> None:
    known_ids = {row.assembly_id for row in rows}
    for row in rows:
        for dep_id in row.allowed_dependency_ids:
            if dep_id == row.assembly_id:
                raise ValueError(f'assembly {row.assembly!r} must not depend on itself')
            if dep_id not in known_ids:
                raise ValueError(
                    f'assembly {row.assembly!r} references unknown dependency id {dep_id!r}'
                )


def _load_policy_payload() -> Dict[str, object]:
    env_key = ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_ENV
    if (
        not os.environ.get(env_key, '').strip()
        and os.environ.get(_ASSEMBLY_DEPENDENCY_LEGACY_ENV, '').strip()
    ):
        env_key = _ASSEMBLY_DEPENDENCY_LEGACY_ENV
    return load_toml_policy_strict(
        env_key=env_key,
        default_rel=ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH,
    )


def _apply_payload(payload: Dict[str, object]) -> None:
    global ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_ASSET_KIND  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_SURFACE_ROLE  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_ASSET_KIND  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_SURFACE_ROLE  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_CONTRACT_ROWS  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES  # noqa: PLW0603

    asset_kind_prefixes, role_asset_kinds = _repo_ontology_indexes()

    contracts = cast(Dict[str, object], payload['contracts'])
    source_asset_kind = _as_string(
        contracts['source_asset_kind'],
        field='contracts.source_asset_kind',
    )
    source_surface_role = _as_string(
        contracts['source_surface_role'],
        field='contracts.source_surface_role',
    )
    target_asset_kind = _as_string(
        contracts['target_asset_kind'],
        field='contracts.target_asset_kind',
    )
    target_surface_role = _as_string(
        contracts['target_surface_role'],
        field='contracts.target_surface_role',
    )

    source_prefix = _validate_repo_contract_binding(
        asset_kind=source_asset_kind,
        surface_role=source_surface_role,
        asset_kind_prefixes=asset_kind_prefixes,
        role_asset_kinds=role_asset_kinds,
        asset_field='contracts.source_asset_kind',
        role_field='contracts.source_surface_role',
    )
    target_prefix = _validate_repo_contract_binding(
        asset_kind=target_asset_kind,
        surface_role=target_surface_role,
        asset_kind_prefixes=asset_kind_prefixes,
        role_asset_kinds=role_asset_kinds,
        asset_field='contracts.target_asset_kind',
        role_field='contracts.target_surface_role',
    )

    rules = cast(Dict[str, object], payload['rules'])
    forbidden_deps = _as_string_tuple(
        rules['core_forbidden_external_dependencies'],
        field='rules.core_forbidden_external_dependencies',
    )
    rows = _parse_contract_rows(
        payload['assembly'],
        source_prefix=source_prefix,
        target_prefix=target_prefix,
    )

    ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_ASSET_KIND = source_asset_kind
    ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_SURFACE_ROLE = source_surface_role
    ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_ASSET_KIND = target_asset_kind
    ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_SURFACE_ROLE = target_surface_role
    ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS = forbidden_deps
    ASSEMBLY_DEPENDENCY_CONTRACT_ROWS = rows
    ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES = {
        row.assembly: tuple(
            _name_from_asset_id(
                dep_id,
                prefix=target_prefix,
                field='assembly.allowed_dependency_ids',
            )
            for dep_id in row.allowed_dependency_ids
        )
        for row in rows
    }


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = _load_policy_payload()
if True:
    _apply_payload(_POLICY_PAYLOAD)
