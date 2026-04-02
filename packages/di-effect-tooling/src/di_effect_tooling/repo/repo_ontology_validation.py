"""Repo ontology validation helpers.

Responsibility: enforce structural RepoOS invariants over typed ontology records.
Usage: import from loaders, generators, and proof scripts that need semantic validation.
Boundary: pure in-memory validation only; no rendering or artifact writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.repo_ontology_catalog_models import RepoAssetKind
from di_effect_tooling.repo.repo_ontology_catalog_models import RepoRelationType
from di_effect_tooling.repo.repo_ontology_common import _best_surface_for_path
from di_effect_tooling.repo.repo_ontology_common import _duplicate_string_issues
from di_effect_tooling.repo.repo_ontology_common import _duplicate_value_issues
from di_effect_tooling.repo.repo_ontology_common import _path_aligns_with_surfaces
from di_effect_tooling.repo.repo_ontology_constants import REPO_PLANES
from di_effect_tooling.repo.repo_ontology_contract_models import RepoAuthorityContract
from di_effect_tooling.repo.repo_ontology_contract_models import RepoOntology
from di_effect_tooling.repo.repo_ontology_surface_models import RepoProjectionContract
from di_effect_tooling.repo.repo_ontology_surface_models import RepoSurfaceRole

# ============================================================================
# Exports
# ============================================================================

__all__ = ['validate_repo_ontology']

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_AUTHORITIES = ('canonical', 'derived')

# ============================================================================
# Public API
# ============================================================================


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
    if ontology is None:
        from di_effect_tooling.repo.repo_ontology_loading import load_repo_ontology

        resolved = load_repo_ontology(root)
    else:
        resolved = ontology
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
    issues.extend(
        _validate_authority_contracts(resolved.authority_contracts, resolved.surface_roles)
    )
    issues.extend(_validate_plane_coverage(resolved))
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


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


def _validate_authority_contracts(
    authorities: Sequence[RepoAuthorityContract],
    surfaces: Sequence[RepoSurfaceRole],
) -> List[str]:
    """Return authority-contract issues.

    Args:
        authorities (Sequence[RepoAuthorityContract]): Input authority contracts.
        surfaces (Sequence[RepoSurfaceRole]): Input surfaces.

    Returns:
        List[str]: Computed result.
    """
    issues: List[str] = []
    issues.extend(_duplicate_value_issues(authorities, key='name', label='authority name'))
    issues.extend(
        _duplicate_value_issues(
            authorities,
            key='owner_path',
            label='authority owner path',
        )
    )
    owner_to_name = {entry.owner_path: entry.name for entry in authorities}
    for entry in authorities:
        issues.extend(
            _validate_authority_contract(
                entry,
                surfaces=surfaces,
                owner_to_name=owner_to_name,
            )
        )
    return issues


def _validate_authority_contract(
    entry: RepoAuthorityContract,
    *,
    surfaces: Sequence[RepoSurfaceRole],
    owner_to_name: Mapping[str, str],
) -> List[str]:
    """Return one authority-contract issue list."""
    issues: List[str] = []
    issues.extend(
        _duplicate_string_issues(
            entry.realization_paths,
            label='authority `{0}` realization path'.format(entry.name),
        )
    )
    issues.extend(
        _duplicate_string_issues(
            entry.derived_paths,
            label='authority `{0}` derived path'.format(entry.name),
        )
    )
    issues.extend(_validate_authority_owner_path(entry, surfaces))
    issues.extend(_validate_authority_path_sets(entry))
    issues.extend(
        _validate_authority_subordinate_paths(
            entry,
            kind='realization',
            paths=entry.realization_paths,
            surfaces=surfaces,
            owner_to_name=owner_to_name,
            required_plane='realization',
        )
    )
    issues.extend(
        _validate_authority_subordinate_paths(
            entry,
            kind='derived',
            paths=entry.derived_paths,
            surfaces=surfaces,
            owner_to_name=owner_to_name,
            disallowed_planes=('truth', 'rule'),
        )
    )
    return issues


def _validate_authority_owner_path(
    entry: RepoAuthorityContract,
    surfaces: Sequence[RepoSurfaceRole],
) -> List[str]:
    """Return owner-path issues for one authority contract."""
    issues: List[str] = []
    owner_surface = _best_surface_for_path(entry.owner_path, surfaces)
    if owner_surface is None:
        issues.append(
            'authority `{0}` owner_path `{1}` is not covered by a declared surface'.format(
                entry.name,
                entry.owner_path,
            )
        )
        return issues
    if owner_surface.plane in ('proof', 'state'):
        issues.append(
            'authority `{0}` owner_path `{1}` resolves to invalid owner plane `{2}`'.format(
                entry.name,
                entry.owner_path,
                owner_surface.plane,
            )
        )
    return issues


def _validate_authority_path_sets(entry: RepoAuthorityContract) -> List[str]:
    """Return set-overlap issues for one authority contract."""
    issues: List[str] = []
    overlap = set(entry.realization_paths).intersection(entry.derived_paths)
    for path in sorted(overlap):
        issues.append(
            'authority `{0}` path `{1}` cannot be both realization and derived'.format(
                entry.name,
                path,
            )
        )
    if entry.owner_path in entry.realization_paths:
        issues.append(
            'authority `{0}` owner_path `{1}` cannot also appear in realization_paths'.format(
                entry.name,
                entry.owner_path,
            )
        )
    if entry.owner_path in entry.derived_paths:
        issues.append(
            'authority `{0}` owner_path `{1}` cannot also appear in derived_paths'.format(
                entry.name,
                entry.owner_path,
            )
        )
    return issues


def _validate_authority_subordinate_paths(
    entry: RepoAuthorityContract,
    *,
    kind: str,
    paths: Sequence[str],
    surfaces: Sequence[RepoSurfaceRole],
    owner_to_name: Mapping[str, str],
    required_plane: str = '',
    disallowed_planes: Tuple[str, ...] = (),
) -> List[str]:
    """Return subordinate path issues for one authority contract."""
    issues: List[str] = []
    for path in paths:
        surface = _best_surface_for_path(path, surfaces)
        issues.extend(
            _validate_authority_subordinate_surface(
                entry,
                kind=kind,
                path=path,
                surface=surface,
                required_plane=required_plane,
                disallowed_planes=disallowed_planes,
            )
        )
        owner_name = owner_to_name.get(path)
        if owner_name is not None and owner_name != entry.name:
            issues.append(
                'authority `{0}` {1} path `{2}` shadows owner path of authority `{3}`'.format(
                    entry.name,
                    kind,
                    path,
                    owner_name,
                )
            )
    return issues


def _validate_authority_subordinate_surface(
    entry: RepoAuthorityContract,
    *,
    kind: str,
    path: str,
    surface: Optional[RepoSurfaceRole],
    required_plane: str,
    disallowed_planes: Tuple[str, ...],
) -> List[str]:
    """Return surface-plane issues for one subordinate path."""
    issues: List[str] = []
    if surface is None:
        issues.append(
            'authority `{0}` {1} path `{2}` is not covered by a declared surface'.format(
                entry.name,
                kind,
                path,
            )
        )
        return issues
    if required_plane and surface.plane != required_plane:
        issues.append(
            'authority `{0}` {1} path `{2}` resolves to non-{3} plane `{4}`'.format(
                entry.name,
                kind,
                path,
                required_plane,
                surface.plane,
            )
        )
    if disallowed_planes and surface.plane in disallowed_planes:
        issues.append(
            'authority `{0}` {1} path `{2}` resolves to owner plane `{3}`'.format(
                entry.name,
                kind,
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
