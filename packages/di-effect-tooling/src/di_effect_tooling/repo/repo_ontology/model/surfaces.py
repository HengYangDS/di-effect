"""Repo ontology surface-model records.

Responsibility: define surface-role and surface-coverage rows for RepoOS metadata.
Usage: import from RepoOS loaders, validators, and compiled-view renderers.
Boundary: frozen record declarations only; no validation or file access.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class RepoSurfaceRole:
    """Canonical surface-role record."""

    path: str
    plane: str
    role: str
    primary_asset_kind: str
    notes: str


@frozen
class RepoSurfaceCoverage:
    """Canonical surface-coverage contract record."""

    surface_path: str
    subject: str
    contracts: tuple[str, ...]
    transition: str
    evidence: tuple[str, ...]
    stop: str
    contract_kinds: tuple[str, ...] = field(factory=tuple)
    transition_kind: str = ''
    evidence_kinds: tuple[str, ...] = field(factory=tuple)
    stop_kind: str = ''
