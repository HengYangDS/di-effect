"""Repo ontology catalog-model records.

Responsibility: define asset-kind and relation-type rows for RepoOS metadata.
Usage: import from RepoOS loading and view helpers that need typed catalog records.
Boundary: frozen record declarations only; no validation or file access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'RepoAssetKind',
    'RepoRelationType',
]

# ============================================================================
# Types and Constants
# ============================================================================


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
