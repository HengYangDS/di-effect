"""Repo ontology compiled-view helpers.

Responsibility: compile validated RepoOS payloads into JSON and markdown views.
Usage: import from generators and diagnostics that emit RepoOS summaries.
Boundary: pure in-memory projection and rendering only; no file writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_tooling.repo.repo_ontology._shared import _asset_kind_dict
from di_effect_tooling.repo.repo_ontology._shared import _authority_dict
from di_effect_tooling.repo.repo_ontology._shared import _projection_dict
from di_effect_tooling.repo.repo_ontology._shared import _relation_type_dict
from di_effect_tooling.repo.repo_ontology._shared import _render_backticked_list
from di_effect_tooling.repo.repo_ontology._shared import _render_path_entry
from di_effect_tooling.repo.repo_ontology._shared import _render_projection_paths
from di_effect_tooling.repo.repo_ontology._shared import _safe_number_from_mapping
from di_effect_tooling.repo.repo_ontology._shared import _safe_string_from_mapping
from di_effect_tooling.repo.repo_ontology._shared import _surface_dict
from di_effect_tooling.repo.repo_ontology._shared import _table_cell
from di_effect_tooling.repo.repo_ontology.constants import REPO_ASSET_KINDS_PATH
from di_effect_tooling.repo.repo_ontology.constants import REPO_AUTHORITY_CONTRACTS_PATH
from di_effect_tooling.repo.repo_ontology.constants import REPO_META_ROOT
from di_effect_tooling.repo.repo_ontology.constants import REPO_PLANES
from di_effect_tooling.repo.repo_ontology.constants import REPO_PROJECTION_CONTRACTS_PATH
from di_effect_tooling.repo.repo_ontology.constants import REPO_RELATION_TYPES_PATH
from di_effect_tooling.repo.repo_ontology.constants import REPO_SURFACE_ROLES_PATH
from di_effect_tooling.repo.repo_ontology.contracts import RepoOntology
from di_effect_tooling.repo.repo_ontology.loading import load_repo_ontology
from di_effect_tooling.repo.repo_ontology.validation import validate_repo_ontology

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'compile_repo_ontology_view',
    'render_repo_ontology_summary',
]

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_AUTHORITIES = ('canonical', 'derived')
_REPO_ROOT_MARKER = '.'
_SOURCE_FILES = {
    'asset_kinds': REPO_ASSET_KINDS_PATH.as_posix(),
    'relation_types': REPO_RELATION_TYPES_PATH.as_posix(),
    'surface_roles': REPO_SURFACE_ROLES_PATH.as_posix(),
    'projection_contracts': REPO_PROJECTION_CONTRACTS_PATH.as_posix(),
    'authority_contracts': REPO_AUTHORITY_CONTRACTS_PATH.as_posix(),
}

# ============================================================================
# Public API
# ============================================================================


def compile_repo_ontology_view(
    ontology: Optional[RepoOntology] = None,
    *,
    root: Optional[Path] = None,
) -> Dict[str, object]:
    """Compile RepoOS records into a JSON-ready view.

    Args:
        ontology (Optional[RepoOntology]): Preloaded RepoOS payload.
        root (Optional[Path]): Repository root override used when ontology is not supplied.

    Returns:
        Dict[str, object]: JSON-ready RepoOS view.

    Raises:
        ValueError: If the supplied RepoOS payload is semantically invalid.
    """
    resolved = ontology or load_repo_ontology(root)
    issues = validate_repo_ontology(resolved)
    if issues:
        raise ValueError('; '.join(issues))

    asset_kind_by_name = {entry.name: entry for entry in resolved.asset_kinds}
    plane_rows = []
    for plane in REPO_PLANES:
        plane_rows.append(
            {
                'name': plane,
                'asset_kinds': [
                    entry.name for entry in resolved.asset_kinds if entry.default_plane == plane
                ],
                'surfaces': [
                    entry.path for entry in resolved.surface_roles if entry.plane == plane
                ],
            }
        )

    return {
        'meta': {
            'root': _REPO_ROOT_MARKER,
            'meta_root': REPO_META_ROOT.as_posix(),
            'planes': list(REPO_PLANES),
            'authorities': list(_REPO_AUTHORITIES),
            'source_files': dict(_SOURCE_FILES),
        },
        'summary': {
            'plane_count': len(REPO_PLANES),
            'asset_kind_count': len(resolved.asset_kinds),
            'relation_type_count': len(resolved.relation_types),
            'surface_count': len(resolved.surface_roles),
            'projection_count': len(resolved.projection_contracts),
            'authority_count': len(resolved.authority_contracts),
        },
        'planes': plane_rows,
        'asset_kinds': [_asset_kind_dict(entry) for entry in resolved.asset_kinds],
        'relation_types': [_relation_type_dict(entry) for entry in resolved.relation_types],
        'surface_roles': [
            _surface_dict(entry, asset_kind_by_name=asset_kind_by_name)
            for entry in resolved.surface_roles
        ],
        'projection_contracts': [
            _projection_dict(entry, surfaces=resolved.surface_roles)
            for entry in resolved.projection_contracts
        ],
        'authority_contracts': [
            _authority_dict(entry, surfaces=resolved.surface_roles)
            for entry in resolved.authority_contracts
        ],
        'indexes': {
            'asset_kind_by_prefix': {entry.id_prefix: entry.name for entry in resolved.asset_kinds},
            'surface_by_path': {
                entry.path: {
                    'plane': entry.plane,
                    'role': entry.role,
                    'primary_asset_kind': entry.primary_asset_kind,
                }
                for entry in resolved.surface_roles
            },
            'projection_outputs': {
                entry.name: list(entry.outputs) for entry in resolved.projection_contracts
            },
            'authority_owner_path': {
                entry.name: entry.owner_path for entry in resolved.authority_contracts
            },
        },
    }


def render_repo_ontology_summary(view: Mapping[str, object]) -> str:
    """Render one markdown summary from a compiled RepoOS view.

    Args:
        view (Mapping[str, object]): Compiled RepoOS view.

    Returns:
        str: Markdown summary.
    """
    meta = cast(Mapping[str, object], view.get('meta', {}))
    summary = view.get('summary', {})
    planes = view.get('planes', [])
    asset_kinds = view.get('asset_kinds', [])
    surface_roles = view.get('surface_roles', [])
    projection_contracts = view.get('projection_contracts', [])
    authority_contracts = view.get('authority_contracts', [])
    relation_types = view.get('relation_types', [])

    lines = _repo_ontology_summary_intro_lines(meta=meta, summary=summary)
    lines.extend(_repo_ontology_source_file_lines(meta.get('source_files', {})))
    lines.extend(_repo_ontology_plane_lines(planes))
    lines.extend(_repo_ontology_asset_kind_lines(asset_kinds))
    lines.extend(_repo_ontology_surface_role_lines(surface_roles))
    lines.extend(_repo_ontology_projection_contract_lines(projection_contracts))
    lines.extend(_repo_ontology_authority_contract_lines(authority_contracts))
    lines.extend(_repo_ontology_relation_type_lines(relation_types))
    return '\n'.join(lines).strip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _repo_ontology_summary_intro_lines(
    *,
    meta: object,
    summary: object,
) -> List[str]:
    """Return summary header lines for the RepoOS markdown view.

    Args:
        meta (object): View metadata mapping.
        summary (object): View summary mapping.

    Returns:
        List[str]: Summary header lines.
    """
    return [
        '# Repo Ontology Summary',
        '',
        '- Meta root: `{0}`'.format(_safe_string_from_mapping(meta, 'meta_root')),
        '- Asset kinds: {0}'.format(_safe_number_from_mapping(summary, 'asset_kind_count')),
        '- Relation types: {0}'.format(_safe_number_from_mapping(summary, 'relation_type_count')),
        '- Surface roles: {0}'.format(_safe_number_from_mapping(summary, 'surface_count')),
        '- Projection contracts: {0}'.format(
            _safe_number_from_mapping(summary, 'projection_count')
        ),
        '- Authority contracts: {0}'.format(_safe_number_from_mapping(summary, 'authority_count')),
    ]


def _repo_ontology_source_file_lines(source_files: object) -> List[str]:
    """Return source-file section lines for the RepoOS markdown view.

    Args:
        source_files (object): Source-files mapping payload.

    Returns:
        List[str]: Source-file section lines.
    """
    lines = _repo_ontology_section_header_lines('Source Files')
    if isinstance(source_files, dict):
        for name, path in source_files.items():
            lines.append('- `{0}`: `{1}`'.format(name, path))
    return lines


def _repo_ontology_plane_lines(planes: object) -> List[str]:
    """Return plane-coverage section lines for the RepoOS markdown view.

    Args:
        planes (object): Plane coverage payload.

    Returns:
        List[str]: Plane-coverage section lines.
    """
    lines = _repo_ontology_section_header_lines(
        'Plane Coverage',
        '| Plane | Asset Kinds | Surfaces |',
        '| --- | --- | --- |',
    )
    if not isinstance(planes, list):
        return lines
    for row in planes:
        if not isinstance(row, dict):
            continue
        resolved_row = cast(Mapping[str, object], row)
        lines.append(
            '| `{0}` | {1} | {2} |'.format(
                _table_cell(_safe_string_from_mapping(resolved_row, 'name')),
                _table_cell(_render_backticked_list(resolved_row.get('asset_kinds'))),
                _table_cell(_render_backticked_list(resolved_row.get('surfaces'))),
            )
        )
    return lines


def _repo_ontology_asset_kind_lines(asset_kinds: object) -> List[str]:
    """Return asset-kind section lines for the RepoOS markdown view.

    Args:
        asset_kinds (object): Asset-kind payload.

    Returns:
        List[str]: Asset-kind section lines.
    """
    lines = _repo_ontology_section_header_lines(
        'Asset Kinds',
        '| Kind | Prefix | Plane | Authority | Canonical Roots |',
        '| --- | --- | --- | --- | --- |',
    )
    if not isinstance(asset_kinds, list):
        return lines
    for row in asset_kinds:
        if not isinstance(row, dict):
            continue
        resolved_row = cast(Mapping[str, object], row)
        lines.append(
            '| `{0}` | `{1}` | `{2}` | `{3}` | {4} |'.format(
                _table_cell(_safe_string_from_mapping(resolved_row, 'name')),
                _table_cell(_safe_string_from_mapping(resolved_row, 'id_prefix')),
                _table_cell(_safe_string_from_mapping(resolved_row, 'default_plane')),
                _table_cell(_safe_string_from_mapping(resolved_row, 'default_authority')),
                _table_cell(_render_backticked_list(resolved_row.get('canonical_roots'))),
            )
        )
    return lines


def _repo_ontology_surface_role_lines(surface_roles: object) -> List[str]:
    """Return surface-role section lines for the RepoOS markdown view.

    Args:
        surface_roles (object): Surface-role payload.

    Returns:
        List[str]: Surface-role section lines.
    """
    lines = _repo_ontology_section_header_lines(
        'Surface Roles',
        '| Path | Plane | Role | Primary Asset Kind |',
        '| --- | --- | --- | --- |',
    )
    if not isinstance(surface_roles, list):
        return lines
    for row in surface_roles:
        if not isinstance(row, dict):
            continue
        resolved_row = cast(Mapping[str, object], row)
        lines.append(
            '| `{0}` | `{1}` | `{2}` | `{3}` |'.format(
                _table_cell(_safe_string_from_mapping(resolved_row, 'path')),
                _table_cell(_safe_string_from_mapping(resolved_row, 'plane')),
                _table_cell(_safe_string_from_mapping(resolved_row, 'role')),
                _table_cell(_safe_string_from_mapping(resolved_row, 'primary_asset_kind')),
            )
        )
    return lines


def _repo_ontology_projection_contract_lines(projection_contracts: object) -> List[str]:
    """Return projection-contract section lines for the RepoOS markdown view.

    Args:
        projection_contracts (object): Projection-contract payload.

    Returns:
        List[str]: Projection-contract section lines.
    """
    lines = _repo_ontology_section_header_lines(
        'Projection Contracts',
        '| Projection | Authority | Inputs | Outputs |',
        '| --- | --- | --- | --- |',
    )
    if not isinstance(projection_contracts, list):
        return lines
    for row in projection_contracts:
        if not isinstance(row, dict):
            continue
        resolved_row = cast(Mapping[str, object], row)
        lines.append(
            '| `{0}` | `{1}` | {2} | {3} |'.format(
                _table_cell(_safe_string_from_mapping(resolved_row, 'name')),
                _table_cell(_safe_string_from_mapping(resolved_row, 'authority')),
                _table_cell(_render_projection_paths(resolved_row.get('canonical_inputs'))),
                _table_cell(_render_projection_paths(resolved_row.get('outputs'))),
            )
        )
    return lines


def _repo_ontology_authority_contract_lines(authority_contracts: object) -> List[str]:
    """Return authority-contract section lines for the RepoOS markdown view.

    Args:
        authority_contracts (object): Authority-contract payload.

    Returns:
        List[str]: Authority-contract section lines.
    """
    lines = _repo_ontology_section_header_lines(
        'Authority Contracts',
        '| Authority | Owner Path | Realization Paths | Derived Paths | Exception Policy |',
        '| --- | --- | --- | --- | --- |',
    )
    if not isinstance(authority_contracts, list):
        return lines
    for row in authority_contracts:
        if not isinstance(row, dict):
            continue
        resolved_row = cast(Mapping[str, object], row)
        lines.append(
            '| `{0}` | {1} | {2} | {3} | `{4}` |'.format(
                _table_cell(_safe_string_from_mapping(resolved_row, 'name')),
                _table_cell(_render_path_entry(resolved_row.get('owner_path'))),
                _table_cell(_render_projection_paths(resolved_row.get('realization_paths'))),
                _table_cell(_render_projection_paths(resolved_row.get('derived_paths'))),
                _table_cell(_safe_string_from_mapping(resolved_row, 'exception_policy')),
            )
        )
    return lines


def _repo_ontology_relation_type_lines(relation_types: object) -> List[str]:
    """Return relation-type section lines for the RepoOS markdown view.

    Args:
        relation_types (object): Relation-type payload.

    Returns:
        List[str]: Relation-type section lines.
    """
    lines = _repo_ontology_section_header_lines(
        'Relation Types',
        '| Relation | Description |',
        '| --- | --- |',
    )
    if not isinstance(relation_types, list):
        return lines
    for row in relation_types:
        if not isinstance(row, dict):
            continue
        lines.append(
            '| `{0}` | {1} |'.format(
                _table_cell(_safe_string_from_mapping(row, 'name')),
                _table_cell(_safe_string_from_mapping(row, 'description')),
            )
        )
    return lines


def _repo_ontology_section_header_lines(title: str, *table_headers: str) -> List[str]:
    """Return one RepoOS summary section header block.

    Args:
        title (str): Section title.
        *table_headers (str): Optional markdown table header rows.

    Returns:
        List[str]: Section header block lines.
    """
    lines = ['', '---', '', '## {0}'.format(title), '']
    lines.extend(table_headers)
    return lines
