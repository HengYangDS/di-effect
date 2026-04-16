"""Import boundary contract policy helpers.

Responsibility: Load typed import-boundary contracts for non-package source scopes.
Usage: Import constants in import-boundary checks.
Boundary: Parse policy file with strict validation and RepoOS cross-checks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_compat.map_backend import map_backend as pmap
from di_effect_core.graph.kernel import GraphEdge
from di_effect_core.graph.kernel import GraphKernel
from di_effect_core.graph.kernel import GraphNode
from di_effect_tooling.repo._repo_contract_common import name_from_prefixed_id
from di_effect_tooling.repo._repo_contract_common import repo_contract_binding_indexes
from di_effect_tooling.repo._repo_contract_common import validate_prefixed_id
from di_effect_tooling.repo._repo_contract_common import validate_repo_contract_binding
from di_effect_tooling.repo.policy_loader import _require_string
from di_effect_tooling.repo.policy_loader import _require_string_tuple
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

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
IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/import_boundary_contracts.toml'
)
IMPORT_BOUNDARY_CONTRACTS_POLICY_PATH = IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH.as_posix()

IMPORT_BOUNDARY_SCAN_ROOTS = None  # type: object
IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES = None  # type: object
IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES = None  # type: object
IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES = None  # type: object
IMPORT_BOUNDARY_CONTRACTS_TARGET_ASSET_KIND = None  # type: object
IMPORT_BOUNDARY_CONTRACTS_TARGET_SURFACE_ROLE = None  # type: object
IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS = None  # type: object
IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX = None  # type: object
IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX = None  # type: object
_IMPORT_BOUNDARY_SOURCE_SCOPE_NODE_KIND = 'source_scope_contract'
_IMPORT_BOUNDARY_TARGET_ASSET_NODE_KIND = 'target_asset'
_IMPORT_BOUNDARY_ALLOWS_RELATION = 'allows'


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
    return _require_string(raw, field=field)


def _as_string_tuple(raw: object, *, field: str, normalize_paths: bool = False) -> Tuple[str, ...]:
    return _require_string_tuple(raw, field=field, normalize_paths=normalize_paths)


def _normalize_path_prefix(value: str) -> str:
    token = normalize_rel_path(value)
    if not token:
        return ''
    if not token.endswith('/'):
        token += '/'
    return token


def _source_scope_node_id(source_scope_id: str) -> str:
    return 'source_scope:{0}'.format(source_scope_id)


def _target_asset_node_id(target_asset_id: str) -> str:
    return 'target_asset:{0}'.format(target_asset_id)


def _asset_id_from_target_node_id(node_id: str) -> str:
    prefix = 'target_asset:'
    if not node_id.startswith(prefix):
        raise ValueError(f'invalid import-boundary target node id {node_id!r}')
    return node_id[len(prefix) :]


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
        source_prefix = validate_repo_contract_binding(
            asset_kind=source_asset_kind,
            surface_role=source_surface_role,
            asset_kind_prefixes=asset_kind_prefixes,
            role_asset_kinds=role_asset_kinds,
            asset_field='source_scope.source_asset_kind',
            role_field='source_scope.source_surface_role',
        )
        source_scope_id = validate_prefixed_id(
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
            validate_prefixed_id(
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


def _relation_graph(rows: Tuple[ImportBoundarySourceScopeContract, ...]) -> GraphKernel:
    """Build one GraphKernel projection for import-boundary allow relations."""
    source_nodes = (
        GraphNode(
            _source_scope_node_id(row.source_scope_id),
            kind=_IMPORT_BOUNDARY_SOURCE_SCOPE_NODE_KIND,
            attributes=pmap(
                {'source_scope_id': row.source_scope_id, 'path_prefix': row.path_prefix}
            ),
        )
        for row in rows
    )
    target_nodes = (
        GraphNode(
            _target_asset_node_id(target_id),
            kind=_IMPORT_BOUNDARY_TARGET_ASSET_NODE_KIND,
            attributes=pmap({'target_asset_id': target_id}),
        )
        for target_id in sorted({target_id for row in rows for target_id in row.allowed_target_ids})
    )
    return (
        GraphKernel()
        .with_nodes(source_nodes)
        .with_nodes(target_nodes)
        .with_edges(
            (
                GraphEdge(
                    source=_source_scope_node_id(row.source_scope_id),
                    relation_type=_IMPORT_BOUNDARY_ALLOWS_RELATION,
                    target=_target_asset_node_id(target_id),
                )
                for row in rows
                for target_id in row.allowed_target_ids
            ),
        )
    )


def _load_policy_payload() -> Dict[str, object]:
    return load_toml_policy_strict(
        env_key=IMPORT_BOUNDARY_CONTRACTS_POLICY_ENV,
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

    asset_kind_prefixes, role_asset_kinds = repo_contract_binding_indexes()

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
    target_prefix = validate_repo_contract_binding(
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
    relation_kernel = _relation_graph(rows)
    allowed_target_ids_by_path_prefix = {
        row.path_prefix: tuple(
            _asset_id_from_target_node_id(target_node_id)
            for target_node_id in relation_kernel.neighbors(
                _source_scope_node_id(row.source_scope_id),
                relation_types=(_IMPORT_BOUNDARY_ALLOWS_RELATION,),
            )
        )
        for row in rows
    }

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
    IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX = allowed_target_ids_by_path_prefix
    IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX = {
        path_prefix: tuple(
            name_from_prefixed_id(
                target_id,
                prefix=target_prefix,
                field='source_scope.allowed_target_ids',
            )
            for target_id in target_ids
        )
        for path_prefix, target_ids in allowed_target_ids_by_path_prefix.items()
    }


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = _load_policy_payload()
if True:
    _apply_payload(_POLICY_PAYLOAD)
