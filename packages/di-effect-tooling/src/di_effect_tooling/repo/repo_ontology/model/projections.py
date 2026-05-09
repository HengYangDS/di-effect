"""Repo ontology projection-model records.

Responsibility: define projection-contract rows for RepoOS metadata.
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
class RepoProjectionContract:
    """Canonical projection-contract record."""

    name: str
    owner: str
    canonical_inputs: Tuple[str, ...]
    outputs: Tuple[str, ...]
    authority: str
    rule: str
