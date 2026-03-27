"""Repo-wide ontology loading, validation, and projection helpers.

Responsibility: Read the canonical RepoOS control-plane inputs and compile reusable views.
Usage: Import from generators, validators, and future RepoOS-aware tooling surfaces.
Boundary: Local file reads and pure in-memory projections only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'REPO_ASSET_KINDS_PATH',
    'REPO_META_ROOT',
    'REPO_ONTOLOGY_OUTPUT_JSON_PATH',
    'REPO_ONTOLOGY_SUMMARY_MD_PATH',
    'REPO_PLANES',
    'REPO_PROJECTION_CONTRACTS_PATH',
    'REPO_RELATION_TYPES_PATH',
    'REPO_SURFACE_ROLES_PATH',
    'RepoAssetKind',
    'RepoOntology',
    'RepoProjectionContract',
    'RepoRelationType',
    'RepoSurfaceRole',
    'compile_repo_ontology_view',
    'load_repo_ontology',
    'load_repo_ontology_strict',
    'render_repo_ontology_summary',
    'validate_repo_ontology',
]

# ============================================================================
# Types and Constants
# ============================================================================

REPO_META_ROOT = Path('.config/tooling/repo/meta')
REPO_ASSET_KINDS_PATH = REPO_META_ROOT / 'asset_kinds.toml'
REPO_RELATION_TYPES_PATH = REPO_META_ROOT / 'relation_types.toml'
REPO_SURFACE_ROLES_PATH = REPO_META_ROOT / 'surface_roles.toml'
REPO_PROJECTION_CONTRACTS_PATH = REPO_META_ROOT / 'projection_contracts.toml'

REPO_ONTOLOGY_OUTPUT_JSON_PATH = Path('var/artifacts/repo/repo_ontology.json')
REPO_ONTOLOGY_SUMMARY_MD_PATH = Path('docs/_generated/repo_ontology_summary.md')

REPO_PLANES = ('truth', 'rule', 'realization', 'proof', 'state')
_REPO_AUTHORITIES = ('canonical', 'derived')
_SOURCE_FILES = {
    'asset_kinds': REPO_ASSET_KINDS_PATH.as_posix(),
    'relation_types': REPO_RELATION_TYPES_PATH.as_posix(),
    'surface_roles': REPO_SURFACE_ROLES_PATH.as_posix(),
    'projection_contracts': REPO_PROJECTION_CONTRACTS_PATH.as_posix(),
}


@frozen
class RepoAssetKind:
    """Canonical asset-kind record.

    Attributes:
        name (str): Stored name.
        id_prefix (str): Stored id prefix.
        default_plane (str): Stored default plane.
        default_authority (str): Stored default authority.
        description (str): Stored description.
        canonical_roots (Tuple[str, ...]): Stored canonical roots.
    """

    name: str
    id_prefix: str
    default_plane: str
    default_authority: str
    description: str
    canonical_roots: Tuple[str, ...]


@frozen
class RepoRelationType:
    """Canonical relation-type record.

    Attributes:
        name (str): Stored name.
        description (str): Stored description.
    """

    name: str
    description: str


@frozen
class RepoSurfaceRole:
    """Canonical surface-role record.

    Attributes:
        path (str): Stored path.
        plane (str): Stored plane.
        role (str): Stored role.
        primary_asset_kind (str): Stored primary asset kind.
        notes (str): Stored notes.
    """

    path: str
    plane: str
    role: str
    primary_asset_kind: str
    notes: str


@frozen
class RepoProjectionContract:
    """Canonical projection-contract record.

    Attributes:
        name (str): Stored name.
        owner (str): Stored owner.
        canonical_inputs (Tuple[str, ...]): Stored canonical inputs.
        outputs (Tuple[str, ...]): Stored outputs.
        authority (str): Stored authority.
        rule (str): Stored rule.
    """

    name: str
    owner: str
    canonical_inputs: Tuple[str, ...]
    outputs: Tuple[str, ...]
    authority: str
    rule: str


@frozen
class RepoOntology:
    """Loaded RepoOS control-plane records.

    Attributes:
        root (str): Stored root.
        asset_kinds (Tuple[RepoAssetKind, ...]): Stored asset kinds.
        relation_types (Tuple[RepoRelationType, ...]): Stored relation types.
        surface_roles (Tuple[RepoSurfaceRole, ...]): Stored surface roles.
        projection_contracts (Tuple[RepoProjectionContract, ...]): Stored projection contracts.
    """

    root: str
    asset_kinds: Tuple[RepoAssetKind, ...]
    relation_types: Tuple[RepoRelationType, ...]
    surface_roles: Tuple[RepoSurfaceRole, ...]
    projection_contracts: Tuple[RepoProjectionContract, ...]


# ============================================================================
# Public API
# ============================================================================


def load_repo_ontology(root: Optional[Path] = None) -> RepoOntology:
    """Load canonical RepoOS records from tracked RepoOS inputs.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        RepoOntology: Loaded RepoOS records.
    """
    resolved_root = (root or repo_root()).resolve()
    asset_payload = _load_toml_table(resolved_root / REPO_ASSET_KINDS_PATH)
    relation_payload = _load_toml_table(resolved_root / REPO_RELATION_TYPES_PATH)
    surface_payload = _load_toml_table(resolved_root / REPO_SURFACE_ROLES_PATH)
    projection_payload = _load_toml_table(resolved_root / REPO_PROJECTION_CONTRACTS_PATH)
    return RepoOntology(
        root=resolved_root.as_posix(),
        asset_kinds=_load_asset_kinds(asset_payload.get('kind', [])),
        relation_types=_load_relation_types(relation_payload.get('relation', [])),
        surface_roles=_load_surface_roles(surface_payload.get('surface', [])),
        projection_contracts=_load_projection_contracts(projection_payload.get('projection', [])),
    )


def load_repo_ontology_strict(root: Optional[Path] = None) -> RepoOntology:
    """Load RepoOS records and raise when semantic validation fails.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        RepoOntology: Loaded and validated RepoOS records.

    Raises:
        ValueError: If validation issues are found.
    """
    ontology = load_repo_ontology(root)
    issues = validate_repo_ontology(ontology)
    if issues:
        raise ValueError('; '.join(issues))
    return ontology


def validate_repo_ontology(
    ontology: Optional[RepoOntology] = None,
    *,
    root: Optional[Path] = None,
) -> Tuple[str, ...]:
    """Return semantic RepoOS validation issues.

    Args:
        ontology (Optional[RepoOntology]): Preloaded RepoOS payload.
        root (Optional[Path]): Repository root override used when ontology is not supplied.

    Returns:
        Tuple[str, ...]: Semantic RepoOS issues.
    """
    resolved = ontology or load_repo_ontology(root)
    issues: List[str] = []
    issues.extend(_validate_asset_kinds(resolved.asset_kinds, resolved.surface_roles))
    issues.extend(_validate_relation_types(resolved.relation_types))
    issues.extend(_validate_surface_roles(resolved.surface_roles, resolved.asset_kinds))
    issues.extend(
        _validate_projection_contracts(
            resolved.projection_contracts,
            resolved.surface_roles,
        )
    )
    issues.extend(_validate_plane_coverage(resolved))
    return tuple(issues)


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
            'root': resolved.root,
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
    relation_types = view.get('relation_types', [])

    lines = _repo_ontology_summary_intro_lines(view=view, meta=meta, summary=summary)
    lines.extend(_repo_ontology_source_file_lines(meta.get('source_files', {})))
    lines.extend(_repo_ontology_plane_lines(planes))
    lines.extend(_repo_ontology_asset_kind_lines(asset_kinds))
    lines.extend(_repo_ontology_surface_role_lines(surface_roles))
    lines.extend(_repo_ontology_projection_contract_lines(projection_contracts))
    lines.extend(_repo_ontology_relation_type_lines(relation_types))
    return '\n'.join(lines).strip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _repo_ontology_summary_intro_lines(
    *,
    view: Mapping[str, object],
    meta: object,
    summary: object,
) -> List[str]:
    """Return summary header lines for the RepoOS markdown view.

    Args:
        view (Mapping[str, object]): Compiled RepoOS view.
        meta (object): View metadata mapping.
        summary (object): View summary mapping.

    Returns:
        List[str]: Summary header lines.
    """
    return [
        '# Repo Ontology Summary',
        '',
        '- Generated at (UTC): {0}'.format(view.get('generated_at_utc', 'unknown')),
        '- Meta root: `{0}`'.format(_safe_string_from_mapping(meta, 'meta_root')),
        '- Asset kinds: {0}'.format(_safe_number_from_mapping(summary, 'asset_kind_count')),
        '- Relation types: {0}'.format(_safe_number_from_mapping(summary, 'relation_type_count')),
        '- Surface roles: {0}'.format(_safe_number_from_mapping(summary, 'surface_count')),
        '- Projection contracts: {0}'.format(
            _safe_number_from_mapping(summary, 'projection_count')
        ),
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
        lines.append(
            '| `{0}` | {1} | {2} |'.format(
                _table_cell(_safe_string_from_mapping(row, 'name')),
                _table_cell(_render_backticked_list(row.get('asset_kinds'))),
                _table_cell(_render_backticked_list(row.get('surfaces'))),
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
        lines.append(
            '| `{0}` | `{1}` | `{2}` | `{3}` | {4} |'.format(
                _table_cell(_safe_string_from_mapping(row, 'name')),
                _table_cell(_safe_string_from_mapping(row, 'id_prefix')),
                _table_cell(_safe_string_from_mapping(row, 'default_plane')),
                _table_cell(_safe_string_from_mapping(row, 'default_authority')),
                _table_cell(_render_backticked_list(row.get('canonical_roots'))),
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
        lines.append(
            '| `{0}` | `{1}` | `{2}` | `{3}` |'.format(
                _table_cell(_safe_string_from_mapping(row, 'path')),
                _table_cell(_safe_string_from_mapping(row, 'plane')),
                _table_cell(_safe_string_from_mapping(row, 'role')),
                _table_cell(_safe_string_from_mapping(row, 'primary_asset_kind')),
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
        lines.append(
            '| `{0}` | `{1}` | {2} | {3} |'.format(
                _table_cell(_safe_string_from_mapping(row, 'name')),
                _table_cell(_safe_string_from_mapping(row, 'authority')),
                _table_cell(_render_projection_paths(row.get('canonical_inputs'))),
                _table_cell(_render_projection_paths(row.get('outputs'))),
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


def _load_toml_table(path: Path) -> Dict[str, object]:
    """Load one TOML file as a table payload.

    Args:
        path (Path): Filesystem path.

    Returns:
        Dict[str, object]: Computed result.

    Raises:
        FileNotFoundError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
        TypeError: Raised when the operation fails.
    """
    try:
        payload = tomllib.loads(read_text(path, encoding='utf-8-sig'))
    except FileNotFoundError:
        raise
    except Exception as exc:
        raise ValueError(f'invalid RepoOS TOML: {path.as_posix()}') from exc
    if not isinstance(payload, dict):
        raise TypeError(f'RepoOS TOML must decode to a table: {path.as_posix()}')
    return payload


def _table_rows(raw: object, *, field: str) -> Tuple[Dict[str, object], ...]:
    """Return one tuple of TOML table rows.

    Args:
        raw (object): Input raw.
        field (str): Input field.

    Returns:
        Tuple[Dict[str, object], ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if not isinstance(raw, list):
        raise TypeError(f'RepoOS field `{field}` must be a list[table]')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'RepoOS field `{field}` must be a list[table]')
        rows.append(dict(item))
    return tuple(rows)


def _required_string(raw: object, *, field: str) -> str:
    """Return one required normalized string.

    Args:
        raw (object): Input raw.
        field (str): Input field.

    Returns:
        str: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
    if not isinstance(raw, str):
        raise TypeError(f'RepoOS field `{field}` must be a string')
    value = raw.strip()
    if not value:
        raise ValueError(f'RepoOS field `{field}` must not be blank')
    return value


def _path_string(raw: object, *, field: str) -> str:
    """Return one normalized relative path string.

    Args:
        raw (object): Input raw.
        field (str): Input field.

    Returns:
        str: Computed result.
    """
    return normalize_rel_path(_required_string(raw, field=field))


def _string_tuple(
    raw: object,
    *,
    field: str,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Return one normalized tuple of strings.

    Args:
        raw (object): Input raw.
        field (str): Input field.
        normalize_paths (bool): Input normalize paths.

    Returns:
        Tuple[str, ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if not isinstance(raw, list):
        raise TypeError(f'RepoOS field `{field}` must be a list[str]')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'RepoOS field `{field}` must be a list[str]')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _load_asset_kinds(raw: object) -> Tuple[RepoAssetKind, ...]:
    """Return loaded asset-kind rows.

    Args:
        raw (object): Input raw.

    Returns:
        Tuple[RepoAssetKind, ...]: Computed result.
    """
    rows = _table_rows(raw, field='kind')
    return tuple(
        RepoAssetKind(
            name=_required_string(item.get('name', ''), field='kind.name'),
            id_prefix=_required_string(item.get('id_prefix', ''), field='kind.id_prefix'),
            default_plane=_required_string(
                item.get('default_plane', ''), field='kind.default_plane'
            ),
            default_authority=_required_string(
                item.get('default_authority', ''),
                field='kind.default_authority',
            ),
            description=_required_string(item.get('description', ''), field='kind.description'),
            canonical_roots=_string_tuple(
                item.get('canonical_roots', []),
                field='kind.canonical_roots',
                normalize_paths=True,
            ),
        )
        for item in rows
    )


def _load_relation_types(raw: object) -> Tuple[RepoRelationType, ...]:
    """Return loaded relation-type rows.

    Args:
        raw (object): Input raw.

    Returns:
        Tuple[RepoRelationType, ...]: Computed result.
    """
    rows = _table_rows(raw, field='relation')
    return tuple(
        RepoRelationType(
            name=_required_string(item.get('name', ''), field='relation.name'),
            description=_required_string(item.get('description', ''), field='relation.description'),
        )
        for item in rows
    )


def _load_surface_roles(raw: object) -> Tuple[RepoSurfaceRole, ...]:
    """Return loaded surface-role rows.

    Args:
        raw (object): Input raw.

    Returns:
        Tuple[RepoSurfaceRole, ...]: Computed result.
    """
    rows = _table_rows(raw, field='surface')
    return tuple(
        RepoSurfaceRole(
            path=_path_string(item.get('path', ''), field='surface.path'),
            plane=_required_string(item.get('plane', ''), field='surface.plane'),
            role=_required_string(item.get('role', ''), field='surface.role'),
            primary_asset_kind=_required_string(
                item.get('primary_asset_kind', ''),
                field='surface.primary_asset_kind',
            ),
            notes=_required_string(item.get('notes', ''), field='surface.notes'),
        )
        for item in rows
    )


def _load_projection_contracts(raw: object) -> Tuple[RepoProjectionContract, ...]:
    """Return loaded projection-contract rows.

    Args:
        raw (object): Input raw.

    Returns:
        Tuple[RepoProjectionContract, ...]: Computed result.
    """
    rows = _table_rows(raw, field='projection')
    return tuple(
        RepoProjectionContract(
            name=_required_string(item.get('name', ''), field='projection.name'),
            owner=_required_string(item.get('owner', ''), field='projection.owner'),
            canonical_inputs=_string_tuple(
                item.get('canonical_inputs', []),
                field='projection.canonical_inputs',
                normalize_paths=True,
            ),
            outputs=_string_tuple(
                item.get('outputs', []),
                field='projection.outputs',
                normalize_paths=True,
            ),
            authority=_required_string(item.get('authority', ''), field='projection.authority'),
            rule=_required_string(item.get('rule', ''), field='projection.rule'),
        )
        for item in rows
    )


def _validate_asset_kinds(
    asset_kinds: Sequence[RepoAssetKind],
    surfaces: Sequence[RepoSurfaceRole],
) -> List[str]:
    """Return asset-kind issues.

    Args:
        asset_kinds (Sequence[RepoAssetKind]): Input asset kinds.
        surfaces (Sequence[RepoSurfaceRole]): Input surfaces.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    issues.extend(_duplicate_value_issues(asset_kinds, key='name', label='asset kind name'))
    issues.extend(
        _duplicate_value_issues(asset_kinds, key='id_prefix', label='asset kind id_prefix')
    )
    for entry in asset_kinds:
        if entry.default_plane not in REPO_PLANES:
            issues.append(
                'asset kind `{0}` uses unknown default_plane `{1}`'.format(
                    entry.name,
                    entry.default_plane,
                )
            )
        if entry.default_authority not in _REPO_AUTHORITIES:
            issues.append(
                'asset kind `{0}` uses unknown default_authority `{1}`'.format(
                    entry.name,
                    entry.default_authority,
                )
            )
        if not entry.canonical_roots:
            issues.append(f'asset kind `{entry.name}` must declare canonical_roots')
        issues.extend(
            _duplicate_string_issues(
                entry.canonical_roots,
                label='asset kind `{0}` canonical root'.format(entry.name),
            )
        )
        for path in entry.canonical_roots:
            if not _path_aligns_with_surfaces(path, surfaces):
                issues.append(
                    'asset kind `{0}` canonical root `{1}` is not covered by a declared surface'.format(
                        entry.name,
                        path,
                    )
                )
    return issues


def _validate_relation_types(relation_types: Sequence[RepoRelationType]) -> List[str]:
    """Return relation-type issues.

    Args:
        relation_types (Sequence[RepoRelationType]): Input relation types.

    Returns:
        List[str]: Computed result.
    """
    return _duplicate_value_issues(relation_types, key='name', label='relation type name')


def _validate_surface_roles(
    surface_roles: Sequence[RepoSurfaceRole],
    asset_kinds: Sequence[RepoAssetKind],
) -> List[str]:
    """Return surface-role issues.

    Args:
        surface_roles (Sequence[RepoSurfaceRole]): Input surface roles.
        asset_kinds (Sequence[RepoAssetKind]): Input asset kinds.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    issues.extend(_duplicate_value_issues(surface_roles, key='path', label='surface path'))
    asset_kind_by_name = {entry.name: entry for entry in asset_kinds}
    for entry in surface_roles:
        if entry.plane not in REPO_PLANES:
            issues.append('surface `{0}` uses unknown plane `{1}`'.format(entry.path, entry.plane))
        primary = asset_kind_by_name.get(entry.primary_asset_kind)
        if primary is None:
            issues.append(
                'surface `{0}` uses unknown primary_asset_kind `{1}`'.format(
                    entry.path,
                    entry.primary_asset_kind,
                )
            )
            continue
        if primary.default_plane != entry.plane:
            issues.append(
                'surface `{0}` plane `{1}` does not match asset kind `{2}` plane `{3}`'.format(
                    entry.path,
                    entry.plane,
                    primary.name,
                    primary.default_plane,
                )
            )
    return issues


def _validate_projection_contracts(
    projections: Sequence[RepoProjectionContract],
    surfaces: Sequence[RepoSurfaceRole],
) -> List[str]:
    """Return projection-contract issues.

    Args:
        projections (Sequence[RepoProjectionContract]): Input projections.
        surfaces (Sequence[RepoSurfaceRole]): Input surfaces.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    issues.extend(_duplicate_value_issues(projections, key='name', label='projection name'))
    for entry in projections:
        if entry.authority not in _REPO_AUTHORITIES:
            issues.append(
                'projection `{0}` uses unknown authority `{1}`'.format(
                    entry.name,
                    entry.authority,
                )
            )
        if not entry.canonical_inputs:
            issues.append(f'projection `{entry.name}` must declare canonical_inputs')
        if not entry.outputs:
            issues.append(f'projection `{entry.name}` must declare outputs')
        issues.extend(
            _duplicate_string_issues(
                entry.canonical_inputs,
                label='projection `{0}` canonical input'.format(entry.name),
            )
        )
        issues.extend(
            _duplicate_string_issues(
                entry.outputs,
                label='projection `{0}` output'.format(entry.name),
            )
        )
        for path in entry.canonical_inputs:
            if not _path_aligns_with_surfaces(path, surfaces):
                issues.append(
                    'projection `{0}` input `{1}` is not covered by a declared surface'.format(
                        entry.name,
                        path,
                    )
                )
        for path in entry.outputs:
            surface = _best_surface_for_path(path, surfaces)
            if surface is None:
                issues.append(
                    'projection `{0}` output `{1}` is not covered by a declared surface'.format(
                        entry.name,
                        path,
                    )
                )
                continue
            if surface.plane == 'truth':
                issues.append(
                    'projection `{0}` output `{1}` resolves to non-derived plane `{2}`'.format(
                        entry.name,
                        path,
                        surface.plane,
                    )
                )
    return issues


def _validate_plane_coverage(ontology: RepoOntology) -> List[str]:
    """Return five-plane coverage issues.

    Args:
        ontology (RepoOntology): Input ontology.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    asset_planes = {entry.default_plane for entry in ontology.asset_kinds}
    surface_planes = {entry.plane for entry in ontology.surface_roles}
    for plane in REPO_PLANES:
        if plane not in asset_planes:
            issues.append(f'repo ontology is missing an asset kind for plane `{plane}`')
        if plane not in surface_planes:
            issues.append(f'repo ontology is missing a surface for plane `{plane}`')
    return issues


def _duplicate_value_issues(
    rows: Iterable[object],
    *,
    key: str,
    label: str,
) -> List[str]:
    """Return duplicate-field issues for frozen row objects.

    Args:
        rows (Iterable[object]): Input rows.
        key (str): Lookup key.
        label (str): Input label.

    Returns:
        List[str]: Computed result.
    """
    seen: Dict[str, str] = {}
    issues: List[str] = []
    for row in rows:
        value = str(getattr(row, key, '')).strip()
        if not value:
            continue
        normalized = value.lower()
        previous = seen.get(normalized)
        if previous is not None and previous != value:
            issues.append('duplicate {0} `{1}` / `{2}`'.format(label, previous, value))
            continue
        if previous is not None:
            issues.append('duplicate {0} `{1}`'.format(label, value))
            continue
        seen[normalized] = value
    return issues


def _duplicate_string_issues(values: Sequence[str], *, label: str) -> List[str]:
    """Return duplicate string-value issues.

    Args:
        values (Sequence[str]): Input values.
        label (str): Input label.

    Returns:
        List[str]: Computed result.
    """
    seen = set()
    issues = []
    for value in values:
        normalized = value.lower()
        if normalized in seen:
            issues.append('duplicate {0} `{1}`'.format(label, value))
            continue
        seen.add(normalized)
    return issues


def _path_aligns_with_surfaces(path: str, surfaces: Sequence[RepoSurfaceRole]) -> bool:
    """Return True when a path token aligns with at least one declared surface.

    Args:
        path (str): Filesystem path.
        surfaces (Sequence[RepoSurfaceRole]): Input surfaces.

    Returns:
        bool: Computed result.
    """
    return _best_surface_for_path(path, surfaces) is not None


def _best_surface_for_path(
    path: str,
    surfaces: Sequence[RepoSurfaceRole],
) -> Optional[RepoSurfaceRole]:
    """Return the most specific matching surface for a path token.

    Args:
        path (str): Filesystem path.
        surfaces (Sequence[RepoSurfaceRole]): Input surfaces.

    Returns:
        Optional[RepoSurfaceRole]: Computed result.
    """
    token = normalize_rel_path(path)
    matches = []
    for surface in surfaces:
        surface_path = surface.path
        if token == surface_path:
            matches.append(surface)
            continue
        if token.startswith(surface_path + '/'):
            matches.append(surface)
            continue
        if surface_path.startswith(token + '/'):
            matches.append(surface)
            continue
    if not matches:
        return None
    return sorted(matches, key=lambda item: len(item.path), reverse=True)[0]


def _asset_kind_dict(entry: RepoAssetKind) -> Dict[str, object]:
    """Return JSON-ready asset-kind row.

    Args:
        entry (RepoAssetKind): Input entry.

    Returns:
        Dict[str, object]: Computed result.
    """
    return {
        'name': entry.name,
        'id_prefix': entry.id_prefix,
        'default_plane': entry.default_plane,
        'default_authority': entry.default_authority,
        'description': entry.description,
        'canonical_roots': list(entry.canonical_roots),
    }


def _relation_type_dict(entry: RepoRelationType) -> Dict[str, object]:
    """Return JSON-ready relation-type row.

    Args:
        entry (RepoRelationType): Input entry.

    Returns:
        Dict[str, object]: Computed result.
    """
    return {'name': entry.name, 'description': entry.description}


def _surface_dict(
    entry: RepoSurfaceRole,
    *,
    asset_kind_by_name: Mapping[str, RepoAssetKind],
) -> Dict[str, object]:
    """Return JSON-ready surface-role row.

    Args:
        entry (RepoSurfaceRole): Input entry.
        asset_kind_by_name (Mapping[str, RepoAssetKind]): Input asset kind by name.

    Returns:
        Dict[str, object]: Computed result.
    """
    primary = asset_kind_by_name[entry.primary_asset_kind]
    return {
        'path': entry.path,
        'plane': entry.plane,
        'role': entry.role,
        'primary_asset_kind': entry.primary_asset_kind,
        'primary_asset_kind_prefix': primary.id_prefix,
        'notes': entry.notes,
    }


def _projection_dict(
    entry: RepoProjectionContract,
    *,
    surfaces: Sequence[RepoSurfaceRole],
) -> Dict[str, object]:
    """Return JSON-ready projection-contract row.

    Args:
        entry (RepoProjectionContract): Input entry.
        surfaces (Sequence[RepoSurfaceRole]): Input surfaces.

    Returns:
        Dict[str, object]: Computed result.
    """
    return {
        'name': entry.name,
        'owner': entry.owner,
        'authority': entry.authority,
        'rule': entry.rule,
        'canonical_inputs': [
            _projection_path_dict(path, surfaces=surfaces) for path in entry.canonical_inputs
        ],
        'outputs': [_projection_path_dict(path, surfaces=surfaces) for path in entry.outputs],
    }


def _projection_path_dict(
    path: str,
    *,
    surfaces: Sequence[RepoSurfaceRole],
) -> Dict[str, object]:
    """Return JSON-ready projection-path row.

    Args:
        path (str): Filesystem path.
        surfaces (Sequence[RepoSurfaceRole]): Input surfaces.

    Returns:
        Dict[str, object]: Computed result.
    """
    surface = _best_surface_for_path(path, surfaces)
    return {
        'path': path,
        'surface_path': None if surface is None else surface.path,
        'surface_role': None if surface is None else surface.role,
        'plane': None if surface is None else surface.plane,
    }


def _safe_string_from_mapping(mapping: object, key: str) -> str:
    """Return a string field from a mapping-like object.

    Args:
        mapping (object): Input mapping.
        key (str): Lookup key.

    Returns:
        str: Computed result.
    """
    if not isinstance(mapping, dict):
        return ''
    value = mapping.get(key, '')
    return str(value).strip()


def _safe_number_from_mapping(mapping: object, key: str) -> object:
    """Return a numeric-like field from a mapping-like object.

    Args:
        mapping (object): Mapping-like payload.
        key (str): Field name to read.

    Returns:
        object: Numeric field value or ``0`` when unavailable.
    """
    if not isinstance(mapping, dict):
        return 0
    value = mapping.get(key, 0)
    return value if isinstance(value, (int, float)) else 0


def _string_list(raw: object) -> List[str]:
    """Return a list of non-empty strings.

    Args:
        raw (object): Input raw.

    Returns:
        List[str]: Computed result.
    """
    if not isinstance(raw, list):
        return []
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            values.append(token)
    return values


def _render_backticked_list(raw: object) -> str:
    """Render a list of string values with markdown code formatting.

    Args:
        raw (object): Raw list payload.

    Returns:
        str: Backticked comma-separated string values.
    """
    return ', '.join('`{0}`'.format(item) for item in _string_list(raw))


def _render_projection_paths(raw: object) -> str:
    """Render one projection-path list for markdown tables.

    Args:
        raw (object): Input raw.

    Returns:
        str: Computed result.
    """
    if not isinstance(raw, list):
        return 'n/a'
    values = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        path = _safe_string_from_mapping(item, 'path')
        plane = _safe_string_from_mapping(item, 'plane')
        if not path:
            continue
        if plane:
            values.append('`{0}` ({1})'.format(path, plane))
        else:
            values.append('`{0}`'.format(path))
    return ', '.join(values) or 'n/a'


def _table_cell(value: str) -> str:
    """Escape markdown table cell content.

    Args:
        value (str): Input value.

    Returns:
        str: Computed result.
    """
    return value.replace('|', '\\|')
