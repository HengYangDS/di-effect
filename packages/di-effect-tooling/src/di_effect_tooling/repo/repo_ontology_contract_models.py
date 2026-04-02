"""Repo ontology contract-model records.

Responsibility: define authority-contract and root ontology rows for RepoOS metadata.
Usage: import from RepoOS loaders, validators, and compiled-view renderers.
Boundary: frozen record declarations only; no validation or file access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.repo_ontology_catalog_models import RepoAssetKind
from di_effect_tooling.repo.repo_ontology_catalog_models import RepoRelationType
from di_effect_tooling.repo.repo_ontology_surface_models import RepoProjectionContract
from di_effect_tooling.repo.repo_ontology_surface_models import RepoSurfaceRole

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'RepoAuthorityContract',
    'RepoOntology',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class RepoAuthorityContract:
    """Canonical authority-contract record.

    Attributes:
        name (str): Stored name.
        owner (str): Stored owner.
        owner_path (str): Stored canonical owner path.
        realization_paths (Tuple[str, ...]): Stored subordinate realization paths.
        derived_paths (Tuple[str, ...]): Stored subordinate non-owner paths.
        exception_policy (str): Stored exception policy.
        notes (str): Stored notes.
    """

    name: str
    owner: str
    owner_path: str
    realization_paths: Tuple[str, ...]
    derived_paths: Tuple[str, ...]
    exception_policy: str
    notes: str


@frozen
class RepoOntology:
    """Loaded RepoOS control-plane records.

    Attributes:
        root (str): Stored root.
        asset_kinds (Tuple[RepoAssetKind, ...]): Stored asset kinds.
        relation_types (Tuple[RepoRelationType, ...]): Stored relation types.
        surface_roles (Tuple[RepoSurfaceRole, ...]): Stored surface roles.
        projection_contracts (Tuple[RepoProjectionContract, ...]): Stored projection contracts.
        authority_contracts (Tuple[RepoAuthorityContract, ...]): Stored authority contracts.
    """

    root: str
    asset_kinds: Tuple[RepoAssetKind, ...]
    relation_types: Tuple[RepoRelationType, ...]
    surface_roles: Tuple[RepoSurfaceRole, ...]
    projection_contracts: Tuple[RepoProjectionContract, ...]
    authority_contracts: Tuple[RepoAuthorityContract, ...]
