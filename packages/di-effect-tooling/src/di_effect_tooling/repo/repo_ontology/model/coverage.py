"""Repo ontology coverage taxonomy records.

Responsibility: define coverage type taxonomies used by RepoOS surface coverage rows.
Usage: import from RepoOS loaders, validators, and compiled-view renderers.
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
class RepoCoverageTaxonomy:
    """Canonical surface-coverage taxonomy record."""

    contract_kinds: Tuple[str, ...]
    evidence_kinds: Tuple[str, ...]
    transition_kinds: Tuple[str, ...]
    stop_kinds: Tuple[str, ...]
