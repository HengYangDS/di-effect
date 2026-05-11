"""Repo ontology row rendering helpers.

Responsibility: Project typed RepoOS records into JSON-ready row fragments.
Usage: Import from RepoOS view helpers that need canonical data projections.
Boundary: Pure in-memory row projection only; markdown/text rendering lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Sequence

from di_effect_tooling.repo.repo_ontology.model.authority import RepoAuthorityContract
from di_effect_tooling.repo.repo_ontology.model.catalog import RepoAssetKind
from di_effect_tooling.repo.repo_ontology.model.catalog import RepoRelationType
from di_effect_tooling.repo.repo_ontology.model.projections import RepoProjectionContract
from di_effect_tooling.repo.repo_ontology.model.surfaces import RepoSurfaceCoverage
from di_effect_tooling.repo.repo_ontology.model.surfaces import RepoSurfaceRole
from di_effect_tooling.repo.repo_ontology.surfaces import best_surface_for_path

# ============================================================================
# Public API
# ============================================================================


def asset_kind_dict(entry: RepoAssetKind) -> Dict[str, object]:
    """Return JSON-ready asset-kind row."""
    return {
        'name': entry.name,
        'id_prefix': entry.id_prefix,
        'default_plane': entry.default_plane,
        'default_authority': entry.default_authority,
        'description': entry.description,
        'canonical_roots': list(entry.canonical_roots),
    }


def relation_type_dict(entry: RepoRelationType) -> Dict[str, object]:
    """Return JSON-ready relation-type row."""
    return {'name': entry.name, 'description': entry.description}


def surface_dict(
    entry: RepoSurfaceRole,
    *,
    asset_kind_by_name: Mapping[str, RepoAssetKind],
) -> Dict[str, object]:
    """Return JSON-ready surface-role row."""
    primary = asset_kind_by_name[entry.primary_asset_kind]
    return {
        'path': entry.path,
        'plane': entry.plane,
        'role': entry.role,
        'primary_asset_kind': entry.primary_asset_kind,
        'primary_asset_kind_prefix': primary.id_prefix,
        'notes': entry.notes,
    }


def surface_coverage_dict(entry: RepoSurfaceCoverage) -> Dict[str, object]:
    """Return JSON-ready surface-coverage row."""
    return {
        'surface_path': entry.surface_path,
        'subject': entry.subject,
        'contracts': list(entry.contracts),
        'contract_kinds': list(entry.contract_kinds),
        'transition': entry.transition,
        'transition_kind': entry.transition_kind,
        'evidence': list(entry.evidence),
        'evidence_kinds': list(entry.evidence_kinds),
        'stop': entry.stop,
        'stop_kind': entry.stop_kind,
    }


def projection_dict(
    entry: RepoProjectionContract,
    *,
    surfaces: Sequence[RepoSurfaceRole],
) -> Dict[str, object]:
    """Return JSON-ready projection-contract row."""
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


def authority_dict(
    entry: RepoAuthorityContract,
    *,
    surfaces: Sequence[RepoSurfaceRole],
) -> Dict[str, object]:
    """Return JSON-ready authority-contract row."""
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


# ============================================================================
# Private Helpers
# ============================================================================


def _projection_path_dict(
    path: str,
    *,
    surfaces: Sequence[RepoSurfaceRole],
) -> Dict[str, object]:
    surface = best_surface_for_path(path, surfaces)
    return {
        'path': path,
        'surface_path': None if surface is None else surface.path,
        'surface_role': None if surface is None else surface.role,
        'plane': None if surface is None else surface.plane,
    }
