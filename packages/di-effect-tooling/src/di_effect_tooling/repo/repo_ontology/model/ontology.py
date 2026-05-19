"""Aggregate ontology records for the RepoOS model.

Responsibility: Define the loaded RepoOS aggregate used by loaders, validators, and views.
Usage: Import from RepoOS loaders, validators, and compiled-view renderers.
Boundary: Frozen record declarations only; no validation or file access.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_tooling.repo.repo_ontology.model.authority import RepoAuthorityContract
from di_effect_tooling.repo.repo_ontology.model.catalog import RepoAssetKind
from di_effect_tooling.repo.repo_ontology.model.catalog import RepoRelationType
from di_effect_tooling.repo.repo_ontology.model.coverage import RepoCoverageTaxonomy
from di_effect_tooling.repo.repo_ontology.model.projections import RepoProjectionContract
from di_effect_tooling.repo.repo_ontology.model.surfaces import RepoSurfaceCoverage
from di_effect_tooling.repo.repo_ontology.model.surfaces import RepoSurfaceRole

# ============================================================================
# Public API
# ============================================================================


@frozen
class RepoOntology:
    """Loaded RepoOS control-plane records."""

    root: str
    asset_kinds: tuple[RepoAssetKind, ...]
    relation_types: tuple[RepoRelationType, ...]
    surface_roles: tuple[RepoSurfaceRole, ...]
    projection_contracts: tuple[RepoProjectionContract, ...]
    authority_contracts: tuple[RepoAuthorityContract, ...]
    coverage_taxonomy: RepoCoverageTaxonomy = field(
        factory=lambda: RepoCoverageTaxonomy(
            contract_kinds=(),
            evidence_kinds=(),
            transition_kinds=(),
            stop_kinds=(),
        )
    )
    surface_coverages: tuple[RepoSurfaceCoverage, ...] = field(factory=tuple)
