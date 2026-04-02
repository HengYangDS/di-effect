"""Repo ontology surface-model records.

Responsibility: define surface-role and projection-contract rows for RepoOS metadata.
Usage: import from RepoOS loaders, validators, and compiled-view renderers.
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
    'RepoProjectionContract',
    'RepoSurfaceRole',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class RepoSurfaceRole:
    """Canonical surface-role record.

    Attributes:
        path (str): Stored path.
        plane (str): Stored plane.
        role (str): Stored role.
        primary_asset_kind (str): Stored primary asset kind.
        notes (str): Stored notes.
    """

    path: str
    plane: str
    role: str
    primary_asset_kind: str
    notes: str


@frozen
class RepoProjectionContract:
    """Canonical projection-contract record.

    Attributes:
        name (str): Stored name.
        owner (str): Stored owner.
        canonical_inputs (Tuple[str, ...]): Stored canonical inputs.
        outputs (Tuple[str, ...]): Stored outputs.
        authority (str): Stored authority.
        rule (str): Stored rule.
    """

    name: str
    owner: str
    canonical_inputs: Tuple[str, ...]
    outputs: Tuple[str, ...]
    authority: str
    rule: str
