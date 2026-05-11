"""Repo ontology catalog-model records.

Responsibility: define asset-kind and relation-type rows for RepoOS metadata.
Usage: import from RepoOS loading and view helpers that need typed catalog records.
Boundary: frozen record declarations only; no validation or file access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class RepoAssetKind:
    """Canonical asset-kind record."""

    name: str
    id_prefix: str
    default_plane: str
    default_authority: str
    description: str
    canonical_roots: Tuple[str, ...]


@frozen
class RepoRelationType:
    """Canonical relation-type record."""

    name: str
    description: str
