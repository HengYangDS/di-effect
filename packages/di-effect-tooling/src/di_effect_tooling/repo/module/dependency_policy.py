"""Module dependency policy helpers.

Responsibility: Load RepoOS-native module dependency policy rows for assembly-internal imports.
Usage: Import constants in module dependency checks.
Boundary: Parse policy file with strict validation and RepoOS cross-checks.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.graph.kernel.graph import GraphKernel
from di_effect_core.graph.kernel.models import GraphEdge
from di_effect_core.graph.kernel.models import GraphNode
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.repo_ontology.bindings import repo_asset_kind_prefixes
from di_effect_tooling.repo.repo_ontology.bindings import resolve_asset_kind_prefix
from di_effect_tooling.repo.repo_ontology.identifiers import validate_prefixed_id
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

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
_LAZY_POLICY_STATE_ATTRIBUTE_NAMES = (
    'MODULE_DEPENDENCY_CONTRACTS_MODULE_ASSET_KIND',
    'MODULE_DEPENDENCY_CONTRACTS_ASSEMBLY_ASSET_KIND',
    'MODULE_DEPENDENCY_SCOPE_ROWS',
    'MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID',
    'MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID',
    'MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY',
)
_MODULE_ASSEMBLY_NODE_KIND = 'assembly_contract'
_MODULE_SCOPE_CONTRACT_NODE_KIND = 'module_scope_contract'
_MODULE_DEPENDENCY_RELATION = 'depends_on'
_MODULE_OWNERSHIP_RELATION = 'owns'
for _lazy_policy_state_name in _LAZY_POLICY_STATE_ATTRIBUTE_NAMES:
    globals().pop(_lazy_policy_state_name, None)
del _lazy_policy_state_name

# ============================================================================
# Public API
# ============================================================================


@frozen
class ModuleDependencyContract:
    """One canonical module dependency contract row."""

    module_scope_id: str
    module_scope: str
    assembly_id: str
    assembly: str
    owned_paths: Tuple[str, ...]
    allowed_dependency_ids: Tuple[str, ...]


@frozen
class ModuleDependencyPolicyState:
    """One fully validated module-dependency policy state."""

    module_asset_kind: str
    assembly_asset_kind: str
    scope_rows: Tuple[ModuleDependencyContract, ...]
    allowed_target_ids_by_scope_id: Dict[str, Tuple[str, ...]]
    owned_paths_by_scope_id: Dict[str, Tuple[str, ...]]
    scope_ids_by_assembly: Dict[str, Tuple[str, ...]]


def load_module_dependency_contracts(root: Optional[Path] = None) -> ModuleDependencyPolicyState:
    """Return the current validated module-dependency policy for one root.

    The loader intentionally reparses policy state on each call so contract checks and
    preflight cache probes cannot reuse stale import-time owned-path state.
    """
    resolved_root = repo_root() if root is None else Path(root).resolve()
    payload = _load_policy_payload_for_root(root)
    return _policy_state_from_payload(payload, root=resolved_root)


# ============================================================================
# Private Helpers
# ============================================================================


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
    value = require_string(raw, field=field, normalize_path=True)
    expected_prefix = f'packages/{assembly}/src/'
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
            require_string(item_dict['module_scope_id'], field='module_scope.module_scope_id'),
            prefix=module_prefix,
            field='module_scope.module_scope_id',
        )
        module_scope = require_string(
            item_dict['module_scope'],
            field='module_scope.module_scope',
        )
        assembly = require_string(item_dict['assembly'], field='module_scope.assembly')
        if not (module_scope == assembly or module_scope.startswith(assembly + '.')):
            raise ValueError(
                'module_scope.module_scope must equal the assembly name or start with assembly.'
            )
        expected_scope_id = f'{module_prefix}:{module_scope}'
        if module_scope_id != expected_scope_id:
            message = (
                'module_scope.module_scope_id must equal '
                f'{expected_scope_id!r} for scope {module_scope!r}'
            )
            raise ValueError(message)
        assembly_id = validate_prefixed_id(
            require_string(item_dict['assembly_id'], field='module_scope.assembly_id'),
            prefix=assembly_prefix,
            field='module_scope.assembly_id',
        )
        expected_assembly_id = f'{assembly_prefix}:{assembly}'
        if assembly_id != expected_assembly_id:
            message = (
                'module_scope.assembly_id must equal '
                f'{expected_assembly_id!r} for assembly {assembly!r}'
            )
            raise ValueError(message)
        owned_paths_raw = require_string_tuple(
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
            for target_id in require_string_tuple(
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
    return (
        GraphKernel()
        .with_nodes(assembly_nodes)
        .with_nodes(module_nodes)
        .with_edges(ownership_edges)
    )


def _validated_dependency_graph(rows: Tuple[ModuleDependencyContract, ...]) -> GraphKernel:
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


def _load_policy_payload_for_root(root: Optional[Path]) -> Dict[str, object]:
    """Return one current policy payload for the requested root."""
    if root is None or os.environ.get(MODULE_DEPENDENCY_CONTRACTS_POLICY_ENV, '').strip():
        return _load_policy_payload()

    policy_path = root.resolve() / MODULE_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH
    try:
        return load_toml_mapping(policy_path, encoding='utf-8')
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f'module dependency contracts policy not found: {policy_path}'
        ) from exc
    except TypeError as exc:
        message = (
            f'module dependency contracts policy must contain a TOML table root: {policy_path}'
        )
        raise TypeError(message) from exc
    except Exception as exc:
        raise ValueError(
            f'module dependency contracts policy is invalid TOML: {policy_path}'
        ) from exc


def _policy_state_from_payload(
    payload: Dict[str, object],
    *,
    root: Path,
) -> ModuleDependencyPolicyState:
    asset_kind_prefixes = repo_asset_kind_prefixes()
    contracts = cast(Dict[str, object], payload['contracts'])
    module_asset_kind = require_string(
        contracts['module_asset_kind'],
        field='contracts.module_asset_kind',
    )
    assembly_asset_kind = require_string(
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
        root=root,
    )
    relation_kernel = _validated_dependency_graph(rows)
    assembly_rows = []
    seen_assembly_ids = set()
    for row in rows:
        if row.assembly_id in seen_assembly_ids:
            continue
        seen_assembly_ids.add(row.assembly_id)
        assembly_rows.append(row)

    return ModuleDependencyPolicyState(
        module_asset_kind=module_asset_kind,
        assembly_asset_kind=assembly_asset_kind,
        scope_rows=rows,
        allowed_target_ids_by_scope_id={
            row.module_scope_id: relation_kernel.neighbors(
                row.module_scope_id,
                relation_types=(_MODULE_DEPENDENCY_RELATION,),
            )
            for row in rows
        },
        owned_paths_by_scope_id={row.module_scope_id: row.owned_paths for row in rows},
        scope_ids_by_assembly={
            row.assembly: relation_kernel.neighbors(
                row.assembly_id,
                relation_types=(_MODULE_OWNERSHIP_RELATION,),
            )
            for row in assembly_rows
        },
    )


@lru_cache(maxsize=1)
def _load_default_policy_state_cached() -> ModuleDependencyPolicyState:
    """Return the lazy default policy state for module attributes."""
    return load_module_dependency_contracts()


def __getattr__(name: str) -> object:
    """Lazily expose default policy-state attributes."""
    if name not in _LAZY_POLICY_STATE_ATTRIBUTE_NAMES:
        msg = f'module {__name__!r} has no attribute {name!r}'
        raise AttributeError(msg)
    policy_state = _load_default_policy_state_cached()
    if name == 'MODULE_DEPENDENCY_CONTRACTS_MODULE_ASSET_KIND':
        return policy_state.module_asset_kind
    if name == 'MODULE_DEPENDENCY_CONTRACTS_ASSEMBLY_ASSET_KIND':
        return policy_state.assembly_asset_kind
    if name == 'MODULE_DEPENDENCY_SCOPE_ROWS':
        return policy_state.scope_rows
    if name == 'MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID':
        return policy_state.allowed_target_ids_by_scope_id
    if name == 'MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID':
        return policy_state.owned_paths_by_scope_id
    return policy_state.scope_ids_by_assembly


def __dir__() -> List[str]:
    """Return module attributes including lazily resolved policy-state names."""
    return sorted(set(globals()) | set(_LAZY_POLICY_STATE_ATTRIBUTE_NAMES))
