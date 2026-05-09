"""Import-boundary source-scope row parsing."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy.contracts.imports.boundary.model import (
    ImportBoundarySourceScopeContract,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.paths.normalization import (
    normalize_path_prefix,
)
from di_effect_tooling.repo.repo_ontology.bindings import validate_repo_contract_binding
from di_effect_tooling.repo.repo_ontology.identifiers import validate_prefixed_id
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Public API
# ============================================================================


def parse_source_scope_rows(
    raw: object,
    *,
    target_prefix: str,
    asset_kind_prefixes: Dict[str, str],
    role_asset_kinds: Dict[str, Set[str]],
) -> Tuple[ImportBoundarySourceScopeContract, ...]:
    """Parse and validate source-scope policy rows."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected source_scope list, got {type(raw).__name__}')
    rows: List[ImportBoundarySourceScopeContract] = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected source_scope list[dict], got {type(item).__name__}')
        item_dict = cast(Dict[str, object], item)
        source_asset_kind = require_string(
            item_dict['source_asset_kind'],
            field='source_scope.source_asset_kind',
        )
        source_surface_role = require_string(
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
            require_string(item_dict['source_scope_id'], field='source_scope.source_scope_id'),
            prefix=source_prefix,
            field='source_scope.source_scope_id',
        )
        path_prefix = normalize_path_prefix(
            require_string(item_dict['path_prefix'], field='source_scope.path_prefix')
        )
        if not path_prefix:
            raise ValueError('source_scope.path_prefix must be non-empty')
        allowed_target_ids = tuple(
            validate_prefixed_id(
                target_id,
                prefix=target_prefix,
                field='source_scope.allowed_target_ids',
            )
            for target_id in require_string_tuple(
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
    validate_unique_rows(row_tuple)
    return row_tuple


def validate_unique_rows(rows: Tuple[ImportBoundarySourceScopeContract, ...]) -> None:
    """Reject duplicate source-scope ids or path prefixes."""
    seen_scope_ids = set()
    seen_path_prefixes = set()
    for row in rows:
        if row.source_scope_id in seen_scope_ids:
            raise ValueError(f'duplicate source_scope_id {row.source_scope_id!r}')
        if row.path_prefix in seen_path_prefixes:
            raise ValueError(f'duplicate path_prefix {row.path_prefix!r}')
        seen_scope_ids.add(row.source_scope_id)
        seen_path_prefixes.add(row.path_prefix)
