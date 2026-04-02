"""Repo ontology private support helpers.

Responsibility: share normalized path, duplicate-detection, and rendering primitives.
Usage: import from RepoOS loading, validation, and view modules.
Boundary: pure in-memory helpers only; no policy loading beyond path normalization.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.repo_ontology_catalog_models import RepoAssetKind
from di_effect_tooling.repo.repo_ontology_catalog_models import RepoRelationType
from di_effect_tooling.repo.repo_ontology_contract_models import RepoAuthorityContract
from di_effect_tooling.repo.repo_ontology_surface_models import RepoProjectionContract
from di_effect_tooling.repo.repo_ontology_surface_models import RepoSurfaceRole

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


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


def _authority_dict(
    entry: RepoAuthorityContract,
    *,
    surfaces: Sequence[RepoSurfaceRole],
) -> Dict[str, object]:
    """Return JSON-ready authority-contract row.

    Args:
        entry (RepoAuthorityContract): Input entry.
        surfaces (Sequence[RepoSurfaceRole]): Input surfaces.

    Returns:
        Dict[str, object]: Computed result.
    """
    return {
        'name': entry.name,
        'owner': entry.owner,
        'owner_path': _projection_path_dict(entry.owner_path, surfaces=surfaces),
        'realization_paths': [
            _projection_path_dict(path, surfaces=surfaces) for path in entry.realization_paths
        ],
        'derived_paths': [
            _projection_path_dict(path, surfaces=surfaces) for path in entry.derived_paths
        ],
        'exception_policy': entry.exception_policy,
        'notes': entry.notes,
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


def _render_path_entry(raw: object) -> str:
    """Render one path mapping entry for markdown tables.

    Args:
        raw (object): Input raw mapping.

    Returns:
        str: Computed result.
    """
    if not isinstance(raw, dict):
        return 'n/a'
    path = _safe_string_from_mapping(raw, 'path')
    plane = _safe_string_from_mapping(raw, 'plane')
    if not path:
        return 'n/a'
    if plane:
        return '`{0}` ({1})'.format(path, plane)
    return '`{0}`'.format(path)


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
