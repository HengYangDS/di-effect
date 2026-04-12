"""Module dependency contract policy helpers.

Responsibility: Load RepoOS-native module dependency contracts for assembly-internal imports.
Usage: Import constants in module dependency checks.
Boundary: Parse policy file with strict validation and RepoOS cross-checks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_core.graph.kernel import GraphEdge
from di_effect_core.graph.kernel import GraphKernel
from di_effect_core.graph.kernel import GraphNode
from di_effect_tooling.repo._repo_contract_common import repo_asset_kind_prefixes
from di_effect_tooling.repo._repo_contract_common import resolve_asset_kind_prefix
from di_effect_tooling.repo._repo_contract_common import validate_prefixed_id
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID',
    'MODULE_DEPENDENCY_CONTRACTS_ASSEMBLY_ASSET_KIND',
    'MODULE_DEPENDENCY_CONTRACTS_MODULE_ASSET_KIND',
    'MODULE_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH',
    'MODULE_DEPENDENCY_CONTRACTS_POLICY_ENV',
    'MODULE_DEPENDENCY_CONTRACTS_POLICY_PATH',
    'MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID',
    'MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY',
    'MODULE_DEPENDENCY_SCOPE_ROWS',
    'ModuleDependencyContract',
]

# ============================================================================
# Types and Constants
# ============================================================================

MODULE_DEPENDENCY_CONTRACTS_POLICY_ENV = 'DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_PATH'
MODULE_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/module_dependency_contracts.toml'
)
MODULE_DEPENDENCY_CONTRACTS_POLICY_PATH = MODULE_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH.as_posix()

MODULE_DEPENDENCY_CONTRACTS_MODULE_ASSET_KIND: object
MODULE_DEPENDENCY_CONTRACTS_ASSEMBLY_ASSET_KIND: object
MODULE_DEPENDENCY_SCOPE_ROWS: object
MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID: object
MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID: object
MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY: object
_MODULE_ASSEMBLY_NODE_KIND = 'assembly_contract'
_MODULE_SCOPE_CONTRACT_NODE_KIND = 'module_scope_contract'
_MODULE_DEPENDENCY_RELATION = 'depends_on'
_MODULE_OWNERSHIP_RELATION = 'owns'


@frozen
class ModuleDependencyContract:
    """One canonical module dependency contract row.

    Attributes:
        module_scope_id (str): Stored module scope id.
        module_scope (str): Stored module scope name.
        assembly_id (str): Stored owning assembly id.
        assembly (str): Stored owning assembly name.
        owned_paths (Tuple[str, ...]): Stored owned repo paths.
        allowed_dependency_ids (Tuple[str, ...]): Stored allowed dependency ids.
    """

    module_scope_id: str
    module_scope: str
    assembly_id: str
    assembly: str
    owned_paths: Tuple[str, ...]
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


def _owned_path_matches(rel_path: str, owned_path: str) -> bool:
    if owned_path.endswith('/'):
        return rel_path.startswith(owned_path)
    return rel_path == owned_path


def _owned_paths_overlap(left: str, right: str) -> bool:
    return _owned_path_matches(left, right) or _owned_path_matches(right, left)


def _normalize_owned_path(
    raw: str,
    *,
    field: str,
    root: Path,
    assembly: str,
) -> str:
    value = normalize_rel_path(_as_string(raw, field=field))
    if not value:
        raise ValueError(f'{field} must be non-empty')
    expected_prefix = 'packages/{0}/src/'.format(assembly)
    if not value.startswith(expected_prefix):
        message = f'{field} must stay under {expected_prefix}'
        raise ValueError(message)
    absolute = root / value.rstrip('/')
    if absolute.is_dir():
        return value.rstrip('/') + '/'
    if absolute.is_file():
        return value.rstrip('/')
    raise ValueError(f'{field} references missing path {value!r}')


def _parse_rows(
    raw: object,
    *,
    module_prefix: str,
    assembly_prefix: str,
    root: Path,
) -> Tuple[ModuleDependencyContract, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected module_scope list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected module_scope list[dict], got {type(item).__name__}')
        item_dict = cast(Dict[str, object], item)
        module_scope_id = validate_prefixed_id(
            _as_string(item_dict['module_scope_id'], field='module_scope.module_scope_id'),
            prefix=module_prefix,
            field='module_scope.module_scope_id',
        )
        module_scope = _as_string(item_dict['module_scope'], field='module_scope.module_scope')
        assembly = _as_string(item_dict['assembly'], field='module_scope.assembly')
        if not (module_scope == assembly or module_scope.startswith(assembly + '.')):
            raise ValueError(
                'module_scope.module_scope must equal the assembly name or start with assembly.'
            )
        expected_scope_id = '{0}:{1}'.format(module_prefix, module_scope)
        if module_scope_id != expected_scope_id:
            message = (
                'module_scope.module_scope_id must equal '
                f'{expected_scope_id!r} for scope {module_scope!r}'
            )
            raise ValueError(message)
        assembly_id = validate_prefixed_id(
            _as_string(item_dict['assembly_id'], field='module_scope.assembly_id'),
            prefix=assembly_prefix,
            field='module_scope.assembly_id',
        )
        expected_assembly_id = '{0}:{1}'.format(assembly_prefix, assembly)
        if assembly_id != expected_assembly_id:
            message = (
                'module_scope.assembly_id must equal '
                f'{expected_assembly_id!r} for assembly {assembly!r}'
            )
            raise ValueError(message)
        owned_paths_raw = _as_string_tuple(
            item_dict['owned_paths'],
            field='module_scope.owned_paths',
        )
        if not owned_paths_raw:
            raise ValueError('module_scope.owned_paths must be non-empty')
        owned_paths = tuple(
            _normalize_owned_path(
                path_value,
                field='module_scope.owned_paths',
                root=root,
                assembly=assembly,
            )
            for path_value in owned_paths_raw
        )
        allowed_dependency_ids = tuple(
            validate_prefixed_id(
                target_id,
                prefix=module_prefix,
                field='module_scope.allowed_dependency_ids',
            )
            for target_id in _as_string_tuple(
                item_dict['allowed_dependency_ids'],
                field='module_scope.allowed_dependency_ids',
            )
        )
        rows.append(
            ModuleDependencyContract(
                module_scope_id=module_scope_id,
                module_scope=module_scope,
                assembly_id=assembly_id,
                assembly=assembly,
                owned_paths=owned_paths,
                allowed_dependency_ids=allowed_dependency_ids,
            )
        )
    _validate_unique_rows(tuple(rows))
    return tuple(rows)


def _validate_unique_rows(rows: Tuple[ModuleDependencyContract, ...]) -> None:
    seen_scope_ids = set()
    seen_scope_names = set()
    seen_owned_paths: List[str] = []
    for row in rows:
        if row.module_scope_id in seen_scope_ids:
            raise ValueError(f'duplicate module_scope_id {row.module_scope_id!r}')
        if row.module_scope in seen_scope_names:
            raise ValueError(f'duplicate module_scope {row.module_scope!r}')
        seen_scope_ids.add(row.module_scope_id)
        seen_scope_names.add(row.module_scope)
        local_owned_paths = set()
        for owned_path in row.owned_paths:
            if owned_path in local_owned_paths:
                message = f'module scope {row.module_scope!r} duplicates owned_path {owned_path!r}'
                raise ValueError(message)
            if any(_owned_paths_overlap(owned_path, previous) for previous in seen_owned_paths):
                raise ValueError(f'module_scope.owned_paths overlaps existing path {owned_path!r}')
            local_owned_paths.add(owned_path)
            seen_owned_paths.append(owned_path)


def _relation_graph(rows: Tuple[ModuleDependencyContract, ...]) -> GraphKernel:
    """Build one GraphKernel projection for module dependency and ownership relations."""
    seen_assembly_ids = set()
    assembly_nodes = []
    for row in rows:
        if row.assembly_id in seen_assembly_ids:
            continue
        seen_assembly_ids.add(row.assembly_id)
        assembly_nodes.append(
            GraphNode(
                row.assembly_id,
                kind=_MODULE_ASSEMBLY_NODE_KIND,
                attributes={'assembly': row.assembly},
            )
        )
    module_nodes = (
        GraphNode(
            row.module_scope_id,
            kind=_MODULE_SCOPE_CONTRACT_NODE_KIND,
            attributes={
                'module_scope': row.module_scope,
                'assembly_id': row.assembly_id,
            },
        )
        for row in rows
    )
    ownership_edges = (
        GraphEdge(
            source=row.assembly_id,
            relation_type=_MODULE_OWNERSHIP_RELATION,
            target=row.module_scope_id,
        )
        for row in rows
    )
<<<<<<< HEAD
    return GraphKernel().with_nodes(assembly_nodes).with_nodes(module_nodes).with_edges(
        ownership_edges
||||||| a4a8a6a8c
def _validate_row_targets(rows: Tuple[ModuleDependencyContract, ...]) -> None:
    rows_by_id = {row.module_scope_id: row for row in rows}
=======
    return (
        GraphKernel()
        .with_nodes(assembly_nodes)
        .with_nodes(module_nodes)
        .with_edges(ownership_edges)
>>>>>>> dev
    )


def _validated_dependency_graph(rows: Tuple[ModuleDependencyContract, ...]) -> GraphKernel:
    """Return one validated dependency graph for module-scope contracts."""
    kernel = _relation_graph(rows)
    for row in rows:
        for dependency_id in row.allowed_dependency_ids:
            if dependency_id == row.module_scope_id:
                message = f'module scope {row.module_scope!r} must not list itself as a dependency'
                raise ValueError(message)
            try:
                kernel = kernel.add_edge(
                    row.module_scope_id,
                    _MODULE_DEPENDENCY_RELATION,
                    dependency_id,
                )
            except ValueError as exc:
                if str(exc) == f'unknown target: {dependency_id}':
                    message = (
                        f'module scope {row.module_scope!r} references unknown '
                        f'dependency id {dependency_id!r}'
                    )
                    raise ValueError(message) from exc
                raise
            owner_ids = kernel.neighbors(
                dependency_id,
                relation_types=(_MODULE_OWNERSHIP_RELATION,),
                direction='incoming',
            )
            if owner_ids != (row.assembly_id,):
                message = (
                    f'module scope {row.module_scope!r} must not target a '
                    f'different assembly via {dependency_id!r}'
                )
                raise ValueError(message)
    return kernel


def _load_policy_payload() -> Dict[str, object]:
    return load_toml_policy_strict(
        env_key=MODULE_DEPENDENCY_CONTRACTS_POLICY_ENV,
        default_rel=MODULE_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH,
    )


def _apply_payload(payload: Dict[str, object]) -> None:
    global MODULE_DEPENDENCY_CONTRACTS_MODULE_ASSET_KIND  # noqa: PLW0603
    global MODULE_DEPENDENCY_CONTRACTS_ASSEMBLY_ASSET_KIND  # noqa: PLW0603
    global MODULE_DEPENDENCY_SCOPE_ROWS  # noqa: PLW0603
    global MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID  # noqa: PLW0603
    global MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID  # noqa: PLW0603
    global MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY  # noqa: PLW0603

    asset_kind_prefixes = repo_asset_kind_prefixes()
    contracts = cast(Dict[str, object], payload['contracts'])
    module_asset_kind = _as_string(
        contracts['module_asset_kind'],
        field='contracts.module_asset_kind',
    )
    assembly_asset_kind = _as_string(
        contracts['assembly_asset_kind'],
        field='contracts.assembly_asset_kind',
    )
    module_prefix = resolve_asset_kind_prefix(
        module_asset_kind,
        field='contracts.module_asset_kind',
        asset_kind_prefixes=asset_kind_prefixes,
    )
    assembly_prefix = resolve_asset_kind_prefix(
        assembly_asset_kind,
        field='contracts.assembly_asset_kind',
        asset_kind_prefixes=asset_kind_prefixes,
    )
    rows = _parse_rows(
        payload['module_scope'],
        module_prefix=module_prefix,
        assembly_prefix=assembly_prefix,
        root=repo_root(),
    )
    relation_kernel = _validated_dependency_graph(rows)
    assembly_rows = []
    seen_assembly_ids = set()
    for row in rows:
        if row.assembly_id in seen_assembly_ids:
            continue
        seen_assembly_ids.add(row.assembly_id)
        assembly_rows.append(row)

    MODULE_DEPENDENCY_CONTRACTS_MODULE_ASSET_KIND = module_asset_kind
    MODULE_DEPENDENCY_CONTRACTS_ASSEMBLY_ASSET_KIND = assembly_asset_kind
    MODULE_DEPENDENCY_SCOPE_ROWS = rows
    MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID = {
        row.module_scope_id: relation_kernel.neighbors(
            row.module_scope_id,
            relation_types=(_MODULE_DEPENDENCY_RELATION,),
        )
        for row in rows
    }
    MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID = {
        row.module_scope_id: row.owned_paths for row in rows
    }
    MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY = {
        row.assembly: relation_kernel.neighbors(
            row.assembly_id,
            relation_types=(_MODULE_OWNERSHIP_RELATION,),
        )
        for row in assembly_rows
    }


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = _load_policy_payload()
if True:
    _apply_payload(_POLICY_PAYLOAD)
