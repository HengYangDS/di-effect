"""Assembly dependency contract policy helpers.

Responsibility: Load RepoOS-native assembly dependency contracts from policy TOML.
Usage: Import constants in assembly dependency checks.
Boundary: Parse policy file with strict validation and RepoOS cross-checks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_core.graph.kernel import GraphKernel
from di_effect_core.graph.kernel import GraphNode
from di_effect_tooling.repo._repo_contract_common import name_from_prefixed_id
from di_effect_tooling.repo._repo_contract_common import repo_contract_binding_indexes
from di_effect_tooling.repo._repo_contract_common import validate_prefixed_id
from di_effect_tooling.repo._repo_contract_common import validate_repo_contract_binding
from di_effect_tooling.repo.policy_loader import _require_string
from di_effect_tooling.repo.policy_loader import _require_string_tuple
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES',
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
ASSEMBLY_DEPENDENCY_CONTRACT_ROWS: object
ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES: object
_ASSEMBLY_CONTRACT_NODE_KIND = 'assembly_contract'
_ASSEMBLY_DEPENDENCY_RELATION = 'depends_on'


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
    return _require_string(raw, field=field)


def _as_string_tuple(raw: object, *, field: str) -> Tuple[str, ...]:
    return _require_string_tuple(raw, field=field)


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
        assembly_id = validate_prefixed_id(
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
                validate_prefixed_id(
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


def _dependency_graph(rows: Tuple[AssemblyDependencyContract, ...]) -> GraphKernel:
    """Build one GraphKernel projection for assembly dependency contracts."""
    return GraphKernel().with_nodes(
        GraphNode(
            row.assembly_id,
            kind=_ASSEMBLY_CONTRACT_NODE_KIND,
            attributes={'assembly': row.assembly},
        )
        for row in rows
    )


def _validated_dependency_graph(rows: Tuple[AssemblyDependencyContract, ...]) -> GraphKernel:
    """Return one validated dependency graph for assembly contracts."""
    rows_by_id = {row.assembly_id: row for row in rows}
    kernel = _dependency_graph(rows)
    for row in rows:
        for dep_id in row.allowed_dependency_ids:
            if dep_id == row.assembly_id:
                raise ValueError(f'assembly {row.assembly!r} must not depend on itself')
            try:
                kernel = kernel.add_edge(
                    row.assembly_id,
                    _ASSEMBLY_DEPENDENCY_RELATION,
                    dep_id,
                )
            except ValueError as exc:
                if str(exc) == f'unknown target: {dep_id}':
                    raise ValueError(
                        f'assembly {row.assembly!r} references unknown dependency id {dep_id!r}'
                    ) from exc
                raise
    cycles = kernel.detect_cycles(relation_types=(_ASSEMBLY_DEPENDENCY_RELATION,))
    if cycles:
        cycle_names = [
<<<<<<< HEAD
            rows_by_id[node_id].assembly
            for node_id in cycles[0]
            if node_id in rows_by_id
        ]
        cycle_path = (*tuple(cycle_names), cycle_names[0])
        message = 'assembly dependency cycle detected: {0}'.format(
            ' -> '.join(cycle_path)
        )
||||||| a4a8a6a8c
=======
            rows_by_id[node_id].assembly for node_id in cycles[0] if node_id in rows_by_id
        ]
        cycle_path = (*tuple(cycle_names), cycle_names[0])
        message = 'assembly dependency cycle detected: {0}'.format(' -> '.join(cycle_path))
>>>>>>> dev
        raise ValueError(message)
    return kernel


def _load_policy_payload() -> Dict[str, object]:
    return load_toml_policy_strict(
        env_key=ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_ENV,
        default_rel=ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH,
    )


def _apply_payload(payload: Dict[str, object]) -> None:
    global ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_ASSET_KIND  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_SURFACE_ROLE  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_ASSET_KIND  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_SURFACE_ROLE  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_CONTRACT_ROWS  # noqa: PLW0603
    global ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES  # noqa: PLW0603

    asset_kind_prefixes, role_asset_kinds = repo_contract_binding_indexes()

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

    source_prefix = validate_repo_contract_binding(
        asset_kind=source_asset_kind,
        surface_role=source_surface_role,
        asset_kind_prefixes=asset_kind_prefixes,
        role_asset_kinds=role_asset_kinds,
        asset_field='contracts.source_asset_kind',
        role_field='contracts.source_surface_role',
    )
    target_prefix = validate_repo_contract_binding(
        asset_kind=target_asset_kind,
        surface_role=target_surface_role,
        asset_kind_prefixes=asset_kind_prefixes,
        role_asset_kinds=role_asset_kinds,
        asset_field='contracts.target_asset_kind',
        role_field='contracts.target_surface_role',
    )

    rows = _parse_contract_rows(
        payload['assembly'],
        source_prefix=source_prefix,
        target_prefix=target_prefix,
    )
    dependency_kernel = _validated_dependency_graph(rows)

    ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_ASSET_KIND = source_asset_kind
    ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_SURFACE_ROLE = source_surface_role
    ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_ASSET_KIND = target_asset_kind
    ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_SURFACE_ROLE = target_surface_role
    ASSEMBLY_DEPENDENCY_CONTRACT_ROWS = rows
    ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES = {
        row.assembly: tuple(
            name_from_prefixed_id(
                dep_id,
                prefix=target_prefix,
                field='assembly.allowed_dependency_ids',
            )
            for dep_id in dependency_kernel.neighbors(
                row.assembly_id,
                relation_types=(_ASSEMBLY_DEPENDENCY_RELATION,),
            )
        )
        for row in rows
    }


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = _load_policy_payload()
if True:
    _apply_payload(_POLICY_PAYLOAD)
