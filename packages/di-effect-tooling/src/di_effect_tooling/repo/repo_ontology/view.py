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
from typing import Sequence
from typing import cast

from di_effect_tooling.repo.repo_ontology.loading import load_repo_ontology
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_ASSET_KINDS_PATH
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_AUTHORITY_CONTRACTS_PATH
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_META_ROOT
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_PLANES
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_PROJECTION_CONTRACTS_PATH
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_RELATION_TYPES_PATH
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_SURFACE_ROLES_PATH
from di_effect_tooling.repo.repo_ontology.model.ontology import RepoOntology
from di_effect_tooling.repo.repo_ontology.model.surfaces import RepoSurfaceRole
from di_effect_tooling.repo.repo_ontology.rendering.rows import asset_kind_dict
from di_effect_tooling.repo.repo_ontology.rendering.rows import authority_dict
from di_effect_tooling.repo.repo_ontology.rendering.rows import projection_dict
from di_effect_tooling.repo.repo_ontology.rendering.rows import relation_type_dict
from di_effect_tooling.repo.repo_ontology.rendering.rows import surface_coverage_dict
from di_effect_tooling.repo.repo_ontology.rendering.rows import surface_dict
from di_effect_tooling.repo.repo_ontology.rendering.text import render_backticked_list
from di_effect_tooling.repo.repo_ontology.rendering.text import render_path_entry
from di_effect_tooling.repo.repo_ontology.rendering.text import render_projection_paths
from di_effect_tooling.repo.repo_ontology.rendering.text import safe_number_from_mapping
from di_effect_tooling.repo.repo_ontology.rendering.text import safe_string_from_mapping
from di_effect_tooling.repo.repo_ontology.rendering.text import table_cell
from di_effect_tooling.repo.repo_ontology.surfaces import best_surface_for_path
from di_effect_tooling.repo.repo_ontology.validation.core import validate_repo_ontology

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
    """Compile RepoOS records into a JSON-ready view."""
    resolved = ontology or load_repo_ontology(root)
    issues = validate_repo_ontology(resolved)
    if issues:
        raise ValueError('; '.join(issues))

    asset_kind_by_name = {entry.name: entry for entry in resolved.asset_kinds}
    coverage_paths = {entry.surface_path for entry in resolved.surface_coverages}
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
            'surface_coverage_count': len(resolved.surface_coverages),
            'coverage_contract_kind_count': len(resolved.coverage_taxonomy.contract_kinds),
            'coverage_transition_kind_count': len(resolved.coverage_taxonomy.transition_kinds),
            'coverage_evidence_kind_count': len(resolved.coverage_taxonomy.evidence_kinds),
            'coverage_stop_kind_count': len(resolved.coverage_taxonomy.stop_kinds),
            'projection_count': len(resolved.projection_contracts),
            'authority_count': len(resolved.authority_contracts),
        },
        'planes': plane_rows,
        'asset_kinds': [asset_kind_dict(entry) for entry in resolved.asset_kinds],
        'relation_types': [relation_type_dict(entry) for entry in resolved.relation_types],
        'surface_roles': [
            surface_dict(entry, asset_kind_by_name=asset_kind_by_name)
            for entry in resolved.surface_roles
        ],
        'coverage_taxonomy': {
            'contract_kinds': list(resolved.coverage_taxonomy.contract_kinds),
            'transition_kinds': list(resolved.coverage_taxonomy.transition_kinds),
            'evidence_kinds': list(resolved.coverage_taxonomy.evidence_kinds),
            'stop_kinds': list(resolved.coverage_taxonomy.stop_kinds),
        },
        'surface_coverage': [surface_coverage_dict(entry) for entry in resolved.surface_coverages],
        'projection_contracts': [
            projection_dict(entry, surfaces=resolved.surface_roles)
            for entry in resolved.projection_contracts
        ],
        'authority_contracts': [
            authority_dict(entry, surfaces=resolved.surface_roles)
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
            'coverage_subject_by_surface': {
                entry.surface_path: entry.subject for entry in resolved.surface_coverages
            },
            'projection_outputs': {
                entry.name: list(entry.outputs) for entry in resolved.projection_contracts
            },
            'authority_owner_path': {
                entry.name: entry.owner_path for entry in resolved.authority_contracts
            },
            'authority_coverage_surfaces': {
                entry.name: _coverage_surfaces_for_paths(
                    (entry.owner_path, *entry.realization_paths, *entry.derived_paths),
                    surfaces=resolved.surface_roles,
                    coverage_paths=coverage_paths,
                )
                for entry in resolved.authority_contracts
            },
            'projection_coverage_surfaces': {
                entry.name: {
                    'inputs': _coverage_surfaces_for_paths(
                        entry.canonical_inputs,
                        surfaces=resolved.surface_roles,
                        coverage_paths=coverage_paths,
                    ),
                    'outputs': _coverage_surfaces_for_paths(
                        entry.outputs,
                        surfaces=resolved.surface_roles,
                        coverage_paths=coverage_paths,
                    ),
                }
                for entry in resolved.projection_contracts
            },
        },
    }


def render_repo_ontology_summary(view: Mapping[str, object]) -> str:
    """Render one markdown summary from a compiled RepoOS view."""
    meta = cast(Mapping[str, object], view.get('meta', {}))
    summary = view.get('summary', {})
    planes = view.get('planes', [])
    asset_kinds = view.get('asset_kinds', [])
    surface_roles = view.get('surface_roles', [])
    coverage_taxonomy = view.get('coverage_taxonomy', {})
    surface_coverage = view.get('surface_coverage', [])
    projection_contracts = view.get('projection_contracts', [])
    authority_contracts = view.get('authority_contracts', [])
    relation_types = view.get('relation_types', [])

    lines = _repo_ontology_summary_intro_lines(meta=meta, summary=summary)
    lines.extend(_repo_ontology_source_file_lines(meta.get('source_files', {})))
    lines.extend(_repo_ontology_plane_lines(planes))
    lines.extend(_repo_ontology_asset_kind_lines(asset_kinds))
    lines.extend(_repo_ontology_surface_role_lines(surface_roles))
    lines.extend(_repo_ontology_coverage_taxonomy_lines(coverage_taxonomy))
    lines.extend(_repo_ontology_surface_coverage_lines(surface_coverage))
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
    return [
        '# Repo Ontology Summary',
        '',
        '- Meta root: `{}`'.format(safe_string_from_mapping(meta, 'meta_root')),
        '- Asset kinds: {}'.format(safe_number_from_mapping(summary, 'asset_kind_count')),
        '- Relation types: {}'.format(safe_number_from_mapping(summary, 'relation_type_count')),
        '- Surface roles: {}'.format(safe_number_from_mapping(summary, 'surface_count')),
        '- Surface coverage contracts: {}'.format(
            safe_number_from_mapping(summary, 'surface_coverage_count')
        ),
        '- Coverage type values: contracts={}, transitions={}, evidence={}, stops={}'.format(
            safe_number_from_mapping(summary, 'coverage_contract_kind_count'),
            safe_number_from_mapping(summary, 'coverage_transition_kind_count'),
            safe_number_from_mapping(summary, 'coverage_evidence_kind_count'),
            safe_number_from_mapping(summary, 'coverage_stop_kind_count'),
        ),
        '- Projection contracts: {}'.format(safe_number_from_mapping(summary, 'projection_count')),
        '- Authority contracts: {}'.format(safe_number_from_mapping(summary, 'authority_count')),
    ]


def _coverage_surfaces_for_paths(
    paths: object,
    *,
    surfaces: object,
    coverage_paths: object,
) -> List[str]:
    if not isinstance(paths, tuple) or not isinstance(coverage_paths, set):
        return []
    if not isinstance(surfaces, tuple):
        return []
    if not all(isinstance(surface, RepoSurfaceRole) for surface in surfaces):
        return []
    surface_rows = cast(Sequence[RepoSurfaceRole], surfaces)
    values: List[str] = []
    for path in paths:
        if not isinstance(path, str):
            continue
        surface = best_surface_for_path(path, surface_rows)
        if surface is None or surface.path not in coverage_paths or surface.path in values:
            continue
        values.append(surface.path)
    return values


def _repo_ontology_source_file_lines(source_files: object) -> List[str]:
    lines = _repo_ontology_section_header_lines('Source Files')
    if isinstance(source_files, dict):
        for name, path in source_files.items():
            lines.append(f'- `{name}`: `{path}`')
    return lines


def _repo_ontology_plane_lines(planes: object) -> List[str]:
    lines = _repo_ontology_section_header_lines(
        'Plane Coverage',
        '| Plane | Asset Kinds | Surfaces |',
        '| --- | --- | --- |',
    )
    if not isinstance(planes, list):
        return lines
    for row in planes:
        row_mapping = _row_mapping(row)
        if row_mapping is None:
            continue
        resolved_row = cast(Mapping[str, object], row)
        lines.append(
            '| `{}` | {} | {} |'.format(
                table_cell(safe_string_from_mapping(row_mapping, 'name')),
                table_cell(render_backticked_list(row_mapping.get('asset_kinds'))),
                table_cell(render_backticked_list(row_mapping.get('surfaces'))),
            )
        )
    return lines


def _repo_ontology_asset_kind_lines(asset_kinds: object) -> List[str]:
    lines = _repo_ontology_section_header_lines(
        'Asset Kinds',
        '| Kind | Prefix | Plane | Authority | Canonical Roots |',
        '| --- | --- | --- | --- | --- |',
    )
    if not isinstance(asset_kinds, list):
        return lines
    for row in asset_kinds:
        row_mapping = _row_mapping(row)
        if row_mapping is None:
            continue
        resolved_row = cast(Mapping[str, object], row)
        lines.append(
            '| `{}` | `{}` | `{}` | `{}` | {} |'.format(
                table_cell(safe_string_from_mapping(row_mapping, 'name')),
                table_cell(safe_string_from_mapping(row_mapping, 'id_prefix')),
                table_cell(safe_string_from_mapping(row_mapping, 'default_plane')),
                table_cell(safe_string_from_mapping(row_mapping, 'default_authority')),
                table_cell(render_backticked_list(row_mapping.get('canonical_roots'))),
            )
        )
    return lines


def _repo_ontology_surface_role_lines(surface_roles: object) -> List[str]:
    lines = _repo_ontology_section_header_lines(
        'Surface Roles',
        '| Path | Plane | Role | Primary Asset Kind |',
        '| --- | --- | --- | --- |',
    )
    if not isinstance(surface_roles, list):
        return lines
    for row in surface_roles:
        row_mapping = _row_mapping(row)
        if row_mapping is None:
            continue
        resolved_row = cast(Mapping[str, object], row)
        lines.append(
            '| `{}` | `{}` | `{}` | `{}` |'.format(
                table_cell(safe_string_from_mapping(row_mapping, 'path')),
                table_cell(safe_string_from_mapping(row_mapping, 'plane')),
                table_cell(safe_string_from_mapping(row_mapping, 'role')),
                table_cell(safe_string_from_mapping(row_mapping, 'primary_asset_kind')),
            )
        )
    return lines


def _repo_ontology_coverage_taxonomy_lines(coverage_taxonomy: object) -> List[str]:
    lines = _repo_ontology_section_header_lines(
        'Coverage Taxonomy',
        '| Axis | Values |',
        '| --- | --- |',
    )
    row_mapping = _row_mapping(coverage_taxonomy)
    if row_mapping is None:
        return lines
    rows = (
        ('Contract Kind', 'contract_kinds'),
        ('Transition Kind', 'transition_kinds'),
        ('Evidence Kind', 'evidence_kinds'),
        ('Stop Kind', 'stop_kinds'),
    )
    for label, key in rows:
        label_cell = table_cell(label)
        values_cell = table_cell(render_backticked_list(row_mapping.get(key)))
        lines.append(f'| {label_cell} | {values_cell} |')
    return lines


def _repo_ontology_surface_coverage_lines(surface_coverage: object) -> List[str]:
    lines = _repo_ontology_section_header_lines(
        'Surface Coverage Contracts',
        '| Surface | Subject | Contract | Transition | Evidence | Stop |',
        '| --- | --- | --- | --- | --- | --- |',
    )
    if not isinstance(surface_coverage, list):
        return lines
    for row in surface_coverage:
        row_mapping = _row_mapping(row)
        if row_mapping is None:
            continue
        lines.append(
            '| `{}` | `{}` | {} | {} | {} | {} |'.format(
                table_cell(safe_string_from_mapping(row_mapping, 'surface_path')),
                table_cell(safe_string_from_mapping(row_mapping, 'subject')),
                table_cell(
                    _render_typed_values(
                        row_mapping.get('contracts'),
                        row_mapping.get('contract_kinds'),
                    )
                ),
                table_cell(
                    _render_typed_scalar(
                        row_mapping.get('transition'),
                        row_mapping.get('transition_kind'),
                    )
                ),
                table_cell(
                    _render_typed_values(
                        row_mapping.get('evidence'),
                        row_mapping.get('evidence_kinds'),
                    )
                ),
                table_cell(
                    _render_typed_scalar(row_mapping.get('stop'), row_mapping.get('stop_kind'))
                ),
            )
        )
    return lines


def _render_typed_scalar(value: object, kind: object) -> str:
    value_text = safe_string_from_mapping({'value': value}, 'value')
    kind_text = safe_string_from_mapping({'kind': kind}, 'kind')
    if not kind_text:
        return value_text
    return f'`{kind_text}`: {value_text}'


def _render_typed_values(values: object, kinds: object) -> str:
    if not isinstance(values, list) or not isinstance(kinds, list):
        return render_backticked_list(values)
    entries = []
    for index, value in enumerate(values):
        kind = kinds[index] if index < len(kinds) else ''
        value_text = str(value)
        if kind:
            entries.append(f'`{kind}`: `{value_text}`')
        else:
            entries.append(f'`{value_text}`')
    return '; '.join(entries)


def _repo_ontology_projection_contract_lines(projection_contracts: object) -> List[str]:
    lines = _repo_ontology_section_header_lines(
        'Projection Contracts',
        '| Projection | Authority | Inputs | Outputs |',
        '| --- | --- | --- | --- |',
    )
    if not isinstance(projection_contracts, list):
        return lines
    for row in projection_contracts:
        row_mapping = _row_mapping(row)
        if row_mapping is None:
            continue
        resolved_row = cast(Mapping[str, object], row)
        lines.append(
            '| `{}` | `{}` | {} | {} |'.format(
                table_cell(safe_string_from_mapping(row_mapping, 'name')),
                table_cell(safe_string_from_mapping(row_mapping, 'authority')),
                table_cell(render_projection_paths(row_mapping.get('canonical_inputs'))),
                table_cell(render_projection_paths(row_mapping.get('outputs'))),
            )
        )
    return lines


def _repo_ontology_authority_contract_lines(authority_contracts: object) -> List[str]:
    lines = _repo_ontology_section_header_lines(
        'Authority Contracts',
        '| Authority | Owner Path | Realization Paths | Derived Paths | Exception Policy |',
        '| --- | --- | --- | --- | --- |',
    )
    if not isinstance(authority_contracts, list):
        return lines
    for row in authority_contracts:
        row_mapping = _row_mapping(row)
        if row_mapping is None:
            continue
        resolved_row = cast(Mapping[str, object], row)
        lines.append(
            '| `{}` | {} | {} | {} | `{}` |'.format(
                table_cell(safe_string_from_mapping(row_mapping, 'name')),
                table_cell(render_path_entry(row_mapping.get('owner_path'))),
                table_cell(render_projection_paths(row_mapping.get('realization_paths'))),
                table_cell(render_projection_paths(row_mapping.get('derived_paths'))),
                table_cell(safe_string_from_mapping(row_mapping, 'exception_policy')),
            )
        )
    return lines


def _repo_ontology_relation_type_lines(relation_types: object) -> List[str]:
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
            '| `{}` | {} |'.format(
                table_cell(safe_string_from_mapping(row, 'name')),
                table_cell(safe_string_from_mapping(row, 'description')),
            )
        )
    return lines


def _row_mapping(row: object) -> Optional[Dict[str, object]]:
    if not isinstance(row, dict):
        return None
    return cast(Dict[str, object], row)


def _repo_ontology_section_header_lines(title: str, *table_headers: str) -> List[str]:
    lines = ['', '---', '', f'## {title}', '']
    lines.extend(table_headers)
    return lines
