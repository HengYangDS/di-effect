"""Shared RepoOS contract validation helpers.

Responsibility: Centralize RepoOS ontology lookups and prefixed-id validation for policy loaders.
Usage: Import from RepoOS-native policy helpers under di_effect_tooling.repo.*.
Boundary: Pure validation helpers only; no policy file IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.repo_ontology.api import load_repo_ontology_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'name_from_prefixed_id',
    'repo_asset_kind_prefixes',
    'repo_contract_binding_indexes',
    'resolve_asset_kind_prefix',
    'validate_prefixed_id',
    'validate_repo_contract_binding',
]

# ============================================================================
# Public API
# ============================================================================


def repo_contract_binding_indexes() -> Tuple[Dict[str, str], Dict[str, Set[str]]]:
    """Return RepoOS asset-kind prefixes and surface-role bindings.

    Returns:
        Tuple[Dict[str, str], Dict[str, Set[str]]]: Asset-kind prefix map and role binding index.
    """
    ontology = load_repo_ontology_strict()
    asset_kind_prefixes = repo_asset_kind_prefixes(ontology=ontology)
    role_asset_kinds: Dict[str, Set[str]] = {}
    for surface in ontology.surface_roles:
        role_asset_kinds.setdefault(surface.role, set()).add(surface.primary_asset_kind)
    return asset_kind_prefixes, role_asset_kinds


def repo_asset_kind_prefixes(*, ontology: object = None) -> Dict[str, str]:
    """Return RepoOS asset-kind prefixes keyed by asset-kind name.

    Args:
        ontology (object): Optional preloaded RepoOS ontology.

    Returns:
        Dict[str, str]: RepoOS asset-kind prefixes keyed by asset-kind name.
    """
    loaded_ontology = load_repo_ontology_strict() if ontology is None else ontology
    asset_kind_prefixes = {}
    for asset_kind in loaded_ontology.asset_kinds:
        asset_kind_prefixes[asset_kind.name] = asset_kind.id_prefix
    return asset_kind_prefixes


def resolve_asset_kind_prefix(
    asset_kind: str,
    *,
    asset_kind_prefixes: Dict[str, str],
    field: str,
) -> str:
    """Return the RepoOS prefix for one known asset kind.

    Args:
        asset_kind (str): RepoOS asset kind referenced by one policy row.
        asset_kind_prefixes (Dict[str, str]): Known RepoOS asset-kind prefixes by asset name.
        field (str): Policy field label for diagnostics.

    Returns:
        str: RepoOS id prefix for the known asset kind.

    Raises:
        ValueError: If the asset kind is not present in the known RepoOS ontology.
    """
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
    """Return the expected prefix for one valid RepoOS asset/surface binding.

    Args:
        asset_kind (str): RepoOS asset kind referenced by the policy row.
        surface_role (str): RepoOS surface role referenced by the policy row.
        asset_kind_prefixes (Dict[str, str]): Known RepoOS asset-kind prefixes by asset name.
        role_asset_kinds (Dict[str, Set[str]]): Supported asset kinds by surface role.
        asset_field (str): Policy field label for asset-kind diagnostics.
        role_field (str): Policy field label for surface-role diagnostics.

    Returns:
        str: Expected RepoOS prefix for the validated asset kind.

    Raises:
        ValueError: If the asset kind is unknown or incompatible with the surface role.
    """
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


def validate_prefixed_id(value: str, *, prefix: str, field: str) -> str:
    """Validate that one normalized id uses the expected RepoOS prefix.

    Args:
        value (str): Candidate RepoOS identifier.
        prefix (str): Expected RepoOS prefix without the trailing colon.
        field (str): Policy field label for diagnostics.

    Returns:
        str: Original identifier when the prefix matches.

    Raises:
        ValueError: If the identifier does not start with the expected prefix.
    """
    expected_prefix = prefix + ':'
    if not value.startswith(expected_prefix):
        raise ValueError(f'{field} must start with {expected_prefix!r}')
    return value


def name_from_prefixed_id(asset_id: str, *, prefix: str, field: str) -> str:
    """Return the suffix portion of one validated RepoOS asset identifier.

    Args:
        asset_id (str): Candidate RepoOS identifier.
        prefix (str): Expected RepoOS prefix without the trailing colon.
        field (str): Policy field label for diagnostics.

    Returns:
        str: Identifier suffix after the prefix separator.
    """
    token = validate_prefixed_id(asset_id, prefix=prefix, field=field)
    return token.split(':', 1)[1]
