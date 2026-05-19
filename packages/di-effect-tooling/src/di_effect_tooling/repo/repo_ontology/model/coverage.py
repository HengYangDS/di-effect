"""Repo ontology coverage taxonomy records.

Responsibility: define coverage type taxonomies used by RepoOS surface coverage rows.
Usage: import from RepoOS loaders, validators, and compiled-view renderers.
Boundary: frozen record declarations only; no validation or file access.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class RepoCoverageTaxonomy:
    """Canonical surface-coverage taxonomy record."""

    contract_kinds: tuple[str, ...]
    evidence_kinds: tuple[str, ...]
    transition_kinds: tuple[str, ...]
    stop_kinds: tuple[str, ...]
