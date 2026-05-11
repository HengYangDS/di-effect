"""RepoOS binding helpers for layout-aware policy loaders.

Responsibility: Resolve RepoOS asset prefixes and validate asset-kind to surface-role bindings.
Usage: Import from RepoOS-native policy helpers under di_effect_tooling.repo.*.
Boundary: Pure validation helpers only; no policy file IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.repo_ontology.loading import load_repo_ontology_strict
from di_effect_tooling.repo.repo_ontology.model.ontology import RepoOntology

# ============================================================================
# Public API
# ============================================================================


def repo_contract_binding_indexes() -> Tuple[Dict[str, str], Dict[str, Set[str]]]:
    """Return RepoOS asset-kind prefixes and surface-role bindings."""
    ontology = load_repo_ontology_strict()
    asset_kind_prefixes = repo_asset_kind_prefixes(ontology=ontology)
    role_asset_kinds: Dict[str, Set[str]] = {}
    for surface in ontology.surface_roles:
        role_asset_kinds.setdefault(surface.role, set()).add(surface.primary_asset_kind)
    return asset_kind_prefixes, role_asset_kinds


def repo_asset_kind_prefixes(*, ontology: Optional[RepoOntology] = None) -> Dict[str, str]:
    """Return RepoOS asset-kind prefixes keyed by asset-kind name."""
    loaded_ontology = load_repo_ontology_strict() if ontology is None else ontology
    asset_kind_prefixes: Dict[str, str] = {}
    for asset_kind in loaded_ontology.asset_kinds:
        asset_kind_prefixes[asset_kind.name] = asset_kind.id_prefix
    return asset_kind_prefixes


def resolve_asset_kind_prefix(
    asset_kind: str,
    *,
    asset_kind_prefixes: Dict[str, str],
    field: str,
) -> str:
    """Return the RepoOS prefix for one known asset kind."""
    prefix = asset_kind_prefixes.get(asset_kind)
    if prefix is None:
        raise ValueError(f'{field} uses unknown RepoOS asset kind {asset_kind!r}')
    return prefix


def validate_repo_contract_binding(
    *,
    asset_kind: str,
    surface_role: str,
    asset_kind_prefixes: Dict[str, str],
    role_asset_kinds: Dict[str, Set[str]],
    asset_field: str,
    role_field: str,
) -> str:
    """Return the expected prefix for one valid RepoOS asset/surface binding."""
    prefix = resolve_asset_kind_prefix(
        asset_kind,
        asset_kind_prefixes=asset_kind_prefixes,
        field=asset_field,
    )
    supported_asset_kinds = role_asset_kinds.get(surface_role, set())
    if asset_kind not in supported_asset_kinds:
        raise ValueError(
            f'{role_field} must resolve to a RepoOS surface role for asset kind {asset_kind!r}'
        )
    return prefix
