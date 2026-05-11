"""Repo ontology validation helpers.

Responsibility: enforce structural RepoOS invariants over typed ontology records.
Usage: import from loaders, generators, and proof scripts that need semantic validation.
Boundary: pure in-memory validation only; no rendering or artifact writes.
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
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.repo_ontology.model.authority import RepoAuthorityContract
from di_effect_tooling.repo.repo_ontology.model.catalog import RepoAssetKind
from di_effect_tooling.repo.repo_ontology.model.catalog import RepoRelationType
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_PLANES
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_PRINCIPLES_PATH
from di_effect_tooling.repo.repo_ontology.model.coverage import RepoCoverageTaxonomy
from di_effect_tooling.repo.repo_ontology.model.ontology import RepoOntology
from di_effect_tooling.repo.repo_ontology.model.projections import RepoProjectionContract
from di_effect_tooling.repo.repo_ontology.model.surfaces import RepoSurfaceCoverage
from di_effect_tooling.repo.repo_ontology.model.surfaces import RepoSurfaceRole
from di_effect_tooling.repo.repo_ontology.surfaces import best_surface_for_path
from di_effect_tooling.repo.repo_ontology.surfaces import path_aligns_with_surfaces
from di_effect_tooling.repo.repo_ontology.validation.duplicates import duplicate_string_issues
from di_effect_tooling.repo.repo_ontology.validation.duplicates import duplicate_value_issues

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
    """Return semantic RepoOS validation issues."""
    if ontology is None:
        from di_effect_tooling.repo.repo_ontology.loading import load_repo_ontology

        resolved = load_repo_ontology(root)
    else:
        resolved = ontology
    issues: List[str] = []
    issues.extend(_validate_asset_kinds(resolved.asset_kinds, resolved.surface_roles))
    issues.extend(_validate_relation_types(resolved.relation_types))
    issues.extend(_validate_surface_roles(resolved.surface_roles, resolved.asset_kinds))
    issues.extend(_validate_coverage_taxonomy(resolved.coverage_taxonomy))
    issues.extend(
        _validate_surface_coverages(
            resolved.surface_coverages,
            resolved.surface_roles,
            resolved.coverage_taxonomy,
            root=root or Path(resolved.root),
        )
    )
    issues.extend(
        _validate_projection_contracts(
            resolved.projection_contracts,
            resolved.surface_roles,
        )
    )
    issues.extend(
        _validate_authority_contracts(resolved.authority_contracts, resolved.surface_roles)
    )
    issues.extend(
        _validate_coverage_bindings(
            authorities=resolved.authority_contracts,
            projections=resolved.projection_contracts,
            surfaces=resolved.surface_roles,
            coverages=resolved.surface_coverages,
        )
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
    issues: List[str] = []
    issues.extend(duplicate_value_issues(asset_kinds, key='name', label='asset kind name'))
    issues.extend(
        duplicate_value_issues(asset_kinds, key='id_prefix', label='asset kind id_prefix')
    )
    for entry in asset_kinds:
        if entry.default_plane not in REPO_PLANES:
            issues.append(
                f'asset kind `{entry.name}` uses unknown default_plane `{entry.default_plane}`'
            )
        if entry.default_authority not in _REPO_AUTHORITIES:
            issues.append(
                f'asset kind `{entry.name}` uses unknown default_authority `{entry.default_authority}`'
            )
        if not entry.canonical_roots:
            issues.append(f'asset kind `{entry.name}` must declare canonical_roots')
        issues.extend(
            duplicate_string_issues(
                entry.canonical_roots,
                label=f'asset kind `{entry.name}` canonical root',
            )
        )
        for path in entry.canonical_roots:
            if not path_aligns_with_surfaces(path, surfaces):
                issues.append(
                    f'asset kind `{entry.name}` canonical root `{path}` is not covered by a declared surface'
                )
    return issues


def _validate_relation_types(relation_types: Sequence[RepoRelationType]) -> List[str]:
    return duplicate_value_issues(relation_types, key='name', label='relation type name')


def _validate_surface_roles(
    surface_roles: Sequence[RepoSurfaceRole],
    asset_kinds: Sequence[RepoAssetKind],
) -> List[str]:
    issues: List[str] = []
    issues.extend(duplicate_value_issues(surface_roles, key='path', label='surface path'))
    asset_kind_by_name = {entry.name: entry for entry in asset_kinds}
    for entry in surface_roles:
        if entry.plane not in REPO_PLANES:
            issues.append(f'surface `{entry.path}` uses unknown plane `{entry.plane}`')
        primary = asset_kind_by_name.get(entry.primary_asset_kind)
        if primary is None:
            issues.append(
                f'surface `{entry.path}` uses unknown primary_asset_kind `{entry.primary_asset_kind}`'
            )
            continue
        if primary.default_plane != entry.plane:
            issues.append(
                f'surface `{entry.path}` plane `{entry.plane}` does not match asset kind `{primary.name}` plane `{primary.default_plane}`'
            )
    return issues


def _validate_coverage_taxonomy(taxonomy: RepoCoverageTaxonomy) -> List[str]:
    issues: List[str] = []
    issues.extend(
        _validate_taxonomy_values(
            taxonomy.contract_kinds,
            label='coverage taxonomy contract kind',
        )
    )
    issues.extend(
        _validate_taxonomy_values(
            taxonomy.evidence_kinds,
            label='coverage taxonomy evidence kind',
        )
    )
    issues.extend(
        _validate_taxonomy_values(
            taxonomy.transition_kinds,
            label='coverage taxonomy transition kind',
        )
    )
    issues.extend(
        _validate_taxonomy_values(
            taxonomy.stop_kinds,
            label='coverage taxonomy stop kind',
        )
    )
    return issues


def _validate_taxonomy_values(values: Sequence[str], *, label: str) -> List[str]:
    issues: List[str] = []
    if not values:
        issues.append(f'{label}s must not be empty')
    issues.extend(duplicate_string_issues(values, label=label))
    return issues


def _validate_surface_coverages(
    surface_coverages: Sequence[RepoSurfaceCoverage],
    surface_roles: Sequence[RepoSurfaceRole],
    taxonomy: RepoCoverageTaxonomy,
    *,
    root: Path,
) -> List[str]:
    issues: List[str] = []
    issues.extend(
        duplicate_value_issues(
            surface_coverages,
            key='surface_path',
            label='surface coverage path',
        )
    )
    surface_paths = {entry.path for entry in surface_roles}
    coverage_paths = {entry.surface_path for entry in surface_coverages}
    subject_ids = _load_required_subject_ids(root)
    for path in sorted(surface_paths.difference(coverage_paths)):
        issues.append(f'surface `{path}` must declare a coverage contract')
    for entry in surface_coverages:
        if entry.surface_path not in surface_paths:
            issues.append(
                f'surface coverage `{entry.surface_path}` does not match a declared surface'
            )
        if not entry.contracts:
            issues.append(f'surface coverage `{entry.surface_path}` must declare contracts')
        if not entry.evidence:
            issues.append(f'surface coverage `{entry.surface_path}` must declare evidence')
        issues.extend(_validate_coverage_type_refs(entry, taxonomy))
        if subject_ids and entry.subject not in subject_ids:
            issues.append(
                f'surface coverage `{entry.surface_path}` subject `{entry.subject}` is not declared in {REPO_PRINCIPLES_PATH.as_posix()}'
            )
        issues.extend(
            duplicate_string_issues(
                entry.contracts,
                label=f'surface coverage `{entry.surface_path}` contract',
            )
        )
        issues.extend(
            duplicate_string_issues(
                entry.evidence,
                label=f'surface coverage `{entry.surface_path}` evidence',
            )
        )
        for contract in entry.contracts:
            if not path_aligns_with_surfaces(contract, surface_roles):
                issues.append(
                    f'surface coverage `{entry.surface_path}` contract `{contract}` is not covered by a declared surface'
                )
    return issues


def _validate_coverage_type_refs(
    entry: RepoSurfaceCoverage,
    taxonomy: RepoCoverageTaxonomy,
) -> List[str]:
    issues: List[str] = []
    issues.extend(
        _validate_parallel_type_refs(
            values=entry.contracts,
            kinds=entry.contract_kinds,
            allowed=taxonomy.contract_kinds,
            label=f'surface coverage `{entry.surface_path}` contract kind',
        )
    )
    issues.extend(
        _validate_parallel_type_refs(
            values=entry.evidence,
            kinds=entry.evidence_kinds,
            allowed=taxonomy.evidence_kinds,
            label=f'surface coverage `{entry.surface_path}` evidence kind',
        )
    )
    issues.extend(
        _validate_single_type_ref(
            entry.transition_kind,
            allowed=taxonomy.transition_kinds,
            label=f'surface coverage `{entry.surface_path}` transition_kind',
        )
    )
    issues.extend(
        _validate_single_type_ref(
            entry.stop_kind,
            allowed=taxonomy.stop_kinds,
            label=f'surface coverage `{entry.surface_path}` stop_kind',
        )
    )
    return issues


def _validate_parallel_type_refs(
    *,
    values: Sequence[str],
    kinds: Sequence[str],
    allowed: Sequence[str],
    label: str,
) -> List[str]:
    issues: List[str] = []
    if len(values) != len(kinds):
        issues.append(f'{label}s must match referenced value count')
    for kind in kinds:
        issues.extend(_validate_single_type_ref(kind, allowed=allowed, label=label))
    return issues


def _validate_single_type_ref(
    kind: str,
    *,
    allowed: Sequence[str],
    label: str,
) -> List[str]:
    if not kind:
        return [f'{label} must not be empty']
    if kind not in allowed:
        return [f'{label} `{kind}` is not declared in coverage taxonomy']
    return []


def _load_required_subject_ids(root: Path) -> Tuple[str, ...]:
    path = root / REPO_PRINCIPLES_PATH
    if not path.is_file():
        return ()
    payload = load_toml_mapping(path, encoding='utf-8')
    coverage = payload.get('coverage', {})
    if not isinstance(coverage, dict):
        return ()
    coverage_payload = cast(Dict[str, object], coverage)
    raw = coverage_payload.get('required_subject_ids', [])
    if not isinstance(raw, list):
        return ()
    values = []
    for item in raw:
        if isinstance(item, str) and item.strip():
            values.append(item.strip())
    return tuple(values)


def _validate_projection_contracts(
    projections: Sequence[RepoProjectionContract],
    surfaces: Sequence[RepoSurfaceRole],
) -> List[str]:
    issues: List[str] = []
    issues.extend(duplicate_value_issues(projections, key='name', label='projection name'))
    for entry in projections:
        if entry.authority not in _REPO_AUTHORITIES:
            issues.append(f'projection `{entry.name}` uses unknown authority `{entry.authority}`')
        if not entry.canonical_inputs:
            issues.append(f'projection `{entry.name}` must declare canonical_inputs')
        if not entry.outputs:
            issues.append(f'projection `{entry.name}` must declare outputs')
        issues.extend(
            duplicate_string_issues(
                entry.canonical_inputs,
                label=f'projection `{entry.name}` canonical input',
            )
        )
        issues.extend(
            duplicate_string_issues(
                entry.outputs,
                label=f'projection `{entry.name}` output',
            )
        )
        for path in entry.canonical_inputs:
            if not path_aligns_with_surfaces(path, surfaces):
                issues.append(
                    f'projection `{entry.name}` input `{path}` is not covered by a declared surface'
                )
        for path in entry.outputs:
            surface = best_surface_for_path(path, surfaces)
            if surface is None:
                issues.append(
                    f'projection `{entry.name}` output `{path}` is not covered by a declared surface'
                )
                continue
            if surface.plane == 'truth':
                issues.append(
                    f'projection `{entry.name}` output `{path}` resolves to non-derived plane `{surface.plane}`'
                )
    return issues


def _validate_authority_contracts(
    authorities: Sequence[RepoAuthorityContract],
    surfaces: Sequence[RepoSurfaceRole],
) -> List[str]:
    issues: List[str] = []
    issues.extend(duplicate_value_issues(authorities, key='name', label='authority name'))
    issues.extend(
        duplicate_value_issues(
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
    issues: List[str] = []
    issues.extend(
        duplicate_string_issues(
            entry.realization_paths,
            label=f'authority `{entry.name}` realization path',
        )
    )
    issues.extend(
        duplicate_string_issues(
            entry.derived_paths,
            label=f'authority `{entry.name}` derived path',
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
    issues: List[str] = []
    owner_surface = best_surface_for_path(entry.owner_path, surfaces)
    if owner_surface is None:
        issues.append(
            f'authority `{entry.name}` owner_path `{entry.owner_path}` is not covered by a declared surface'
        )
        return issues
    if owner_surface.plane in ('proof', 'state'):
        issues.append(
            f'authority `{entry.name}` owner_path `{entry.owner_path}` resolves to invalid owner plane `{owner_surface.plane}`'
        )
    return issues


def _validate_authority_path_sets(entry: RepoAuthorityContract) -> List[str]:
    issues: List[str] = []
    overlap = set(entry.realization_paths).intersection(entry.derived_paths)
    for path in sorted(overlap):
        issues.append(
            f'authority `{entry.name}` path `{path}` cannot be both realization and derived'
        )
    if entry.owner_path in entry.realization_paths:
        issues.append(
            f'authority `{entry.name}` owner_path `{entry.owner_path}` cannot also appear in realization_paths'
        )
    if entry.owner_path in entry.derived_paths:
        issues.append(
            f'authority `{entry.name}` owner_path `{entry.owner_path}` cannot also appear in derived_paths'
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
    issues: List[str] = []
    for path in paths:
        surface = best_surface_for_path(path, surfaces)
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
                f'authority `{entry.name}` {kind} path `{path}` shadows owner path of authority `{owner_name}`'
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
    issues: List[str] = []
    if surface is None:
        issues.append(
            f'authority `{entry.name}` {kind} path `{path}` is not covered by a declared surface'
        )
        return issues
    if required_plane and surface.plane != required_plane:
        issues.append(
            f'authority `{entry.name}` {kind} path `{path}` resolves to non-{required_plane} plane `{surface.plane}`'
        )
    if disallowed_planes and surface.plane in disallowed_planes:
        issues.append(
            f'authority `{entry.name}` {kind} path `{path}` resolves to owner plane `{surface.plane}`'
        )
    return issues


def _validate_coverage_bindings(
    *,
    authorities: Sequence[RepoAuthorityContract],
    projections: Sequence[RepoProjectionContract],
    surfaces: Sequence[RepoSurfaceRole],
    coverages: Sequence[RepoSurfaceCoverage],
) -> List[str]:
    issues: List[str] = []
    coverage_paths = {entry.surface_path for entry in coverages}
    for authority in authorities:
        issues.extend(
            _validate_bound_path_has_coverage(
                path=authority.owner_path,
                owner=f'authority `{authority.name}` owner_path',
                surfaces=surfaces,
                coverage_paths=coverage_paths,
            )
        )
        for path in authority.realization_paths:
            issues.extend(
                _validate_bound_path_has_coverage(
                    path=path,
                    owner=f'authority `{authority.name}` realization path',
                    surfaces=surfaces,
                    coverage_paths=coverage_paths,
                )
            )
        for path in authority.derived_paths:
            issues.extend(
                _validate_bound_path_has_coverage(
                    path=path,
                    owner=f'authority `{authority.name}` derived path',
                    surfaces=surfaces,
                    coverage_paths=coverage_paths,
                )
            )
    for projection in projections:
        for path in projection.canonical_inputs:
            issues.extend(
                _validate_bound_path_has_coverage(
                    path=path,
                    owner=f'projection `{projection.name}` input',
                    surfaces=surfaces,
                    coverage_paths=coverage_paths,
                )
            )
        for path in projection.outputs:
            issues.extend(
                _validate_bound_path_has_coverage(
                    path=path,
                    owner=f'projection `{projection.name}` output',
                    surfaces=surfaces,
                    coverage_paths=coverage_paths,
                )
            )
    return issues


def _validate_bound_path_has_coverage(
    *,
    path: str,
    owner: str,
    surfaces: Sequence[RepoSurfaceRole],
    coverage_paths: Set[str],
) -> List[str]:
    surface = best_surface_for_path(path, surfaces)
    if surface is None:
        return []
    if surface.path in coverage_paths:
        return []
    return [f'{owner} `{path}` resolves to surface `{surface.path}` without coverage contract']


def _validate_plane_coverage(ontology: RepoOntology) -> List[str]:
    issues: List[str] = []
    asset_planes = {entry.default_plane for entry in ontology.asset_kinds}
    surface_planes = {entry.plane for entry in ontology.surface_roles}
    for plane in REPO_PLANES:
        if plane not in asset_planes:
            issues.append(f'repo ontology is missing an asset kind for plane `{plane}`')
        if plane not in surface_planes:
            issues.append(f'repo ontology is missing a surface for plane `{plane}`')
    return issues
