"""Import-boundary policy state loading."""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import cast

from di_effect_tooling.repo.policy.contracts.imports.boundary.model import (
    ImportBoundaryForbiddenModuleImportContract,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.model import (
    ImportBoundarySourceScopeContract,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.ontology.relations import (
    allowed_target_node_ids,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.ontology.relations import (
    asset_id_from_target_node_id,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.ontology.relations import (
    relation_graph,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.ontology.rows import (
    parse_source_scope_rows,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.policy.settings import (
    IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.policy.settings import (
    IMPORT_BOUNDARY_CONTRACTS_POLICY_ENV,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.policy.settings import (
    IMPORT_BOUNDARY_LAZY_POLICY_ATTRIBUTE_NAMES,
)
from di_effect_tooling.repo.repo_ontology.bindings import repo_contract_binding_indexes
from di_effect_tooling.repo.repo_ontology.bindings import validate_repo_contract_binding
from di_effect_tooling.repo.repo_ontology.identifiers import name_from_prefixed_id
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from collections.abc import Mapping

    IMPORT_BOUNDARY_SCAN_ROOTS: tuple[str, ...]
    IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES: tuple[str, ...]
    IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES: tuple[str, ...]
    IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES: frozenset[str]
    IMPORT_BOUNDARY_FORBIDDEN_MODULE_IMPORT_ROWS: tuple[
        ImportBoundaryForbiddenModuleImportContract,
        ...,
    ]
    IMPORT_BOUNDARY_CONTRACTS_TARGET_ASSET_KIND: str
    IMPORT_BOUNDARY_CONTRACTS_TARGET_SURFACE_ROLE: str
    IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS: tuple[ImportBoundarySourceScopeContract, ...]
    IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX: dict[str, tuple[str, ...]]
    IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX: dict[str, tuple[str, ...]]

# ============================================================================
# Public API
# ============================================================================


def scan_roots() -> tuple[str, ...]:
    """Return the canonical import-boundary scan roots."""
    return cast('tuple[str, ...]', _default_policy_values()['IMPORT_BOUNDARY_SCAN_ROOTS'])


def parse_forbidden_module_import_rows(
    raw: object,
) -> tuple[ImportBoundaryForbiddenModuleImportContract, ...]:
    """Parse module-import rules that are owner-bound rather than package-public."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected forbidden_module_import list, got {type(raw).__name__}')
    rows = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(
                f'Expected forbidden_module_import list[dict], got {type(item).__name__}'
            )
        row = cast('Mapping[str, object]', item)
        module = require_string(row.get('module'), field='forbidden_module_import.module')
        allowed_path_prefixes = require_string_tuple(
            row.get('allowed_path_prefixes', []),
            field='forbidden_module_import.allowed_path_prefixes',
            normalize_paths=True,
        )
        if module in seen:
            raise ValueError(f'Duplicate forbidden_module_import.module: {module}')
        seen.add(module)
        rows.append(
            ImportBoundaryForbiddenModuleImportContract(
                module=module,
                allowed_path_prefixes=allowed_path_prefixes,
            )
        )
    return tuple(rows)


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_policy_payload(values: dict[str, object], payload: dict) -> None:
    asset_kind_prefixes, role_asset_kinds = repo_contract_binding_indexes()

    scan = cast('dict[str, object]', payload['scan'])
    rules = cast('dict[str, object]', payload['rules'])
    contracts = cast('dict[str, object]', payload['contracts'])

    target_asset_kind = require_string(
        contracts['target_asset_kind'],
        field='contracts.target_asset_kind',
    )
    target_surface_role = require_string(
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

    rows = parse_source_scope_rows(
        payload['source_scope'],
        target_prefix=target_prefix,
        asset_kind_prefixes=asset_kind_prefixes,
        role_asset_kinds=role_asset_kinds,
    )
    relation_kernel = relation_graph(rows)
    allowed_target_ids_by_path_prefix = {
        row.path_prefix: tuple(
            asset_id_from_target_node_id(target_node_id)
            for target_node_id in allowed_target_node_ids(
                relation_kernel,
                row.source_scope_id,
            )
        )
        for row in rows
    }

    values['IMPORT_BOUNDARY_SCAN_ROOTS'] = require_string_tuple(
        scan['roots'],
        field='scan.roots',
        normalize_paths=True,
    )
    values['IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES'] = require_string_tuple(
        scan['internal_module_exempt_path_prefixes'],
        field='scan.internal_module_exempt_path_prefixes',
        normalize_paths=True,
    )
    values['IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES'] = require_string_tuple(
        rules['forbidden_internal_module_prefixes'],
        field='rules.forbidden_internal_module_prefixes',
    )
    values['IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES'] = frozenset(
        require_string_tuple(
            rules['forbidden_core_primitive_class_names'],
            field='rules.forbidden_core_primitive_class_names',
        )
    )
    values['IMPORT_BOUNDARY_FORBIDDEN_MODULE_IMPORT_ROWS'] = parse_forbidden_module_import_rows(
        payload.get('forbidden_module_import', [])
    )
    values['IMPORT_BOUNDARY_CONTRACTS_TARGET_ASSET_KIND'] = target_asset_kind
    values['IMPORT_BOUNDARY_CONTRACTS_TARGET_SURFACE_ROLE'] = target_surface_role
    values['IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS'] = rows
    values['IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX'] = allowed_target_ids_by_path_prefix
    values['IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX'] = {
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

_default_policy_values = bind_lazy_toml_policy_attributes(
    globals(),
    names=IMPORT_BOUNDARY_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=IMPORT_BOUNDARY_CONTRACTS_POLICY_ENV,
    default_rel=IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH,
    apply_payload=_apply_policy_payload,
)
