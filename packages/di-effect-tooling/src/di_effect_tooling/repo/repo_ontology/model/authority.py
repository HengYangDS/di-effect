"""Authority records for the RepoOS model.

Responsibility: Define canonical authority declarations for RepoOS metadata.
Usage: Import from RepoOS loaders, validators, and renderers that operate on authority rows.
Boundary: Frozen record declarations only; no validation or file access.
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
class RepoAuthorityContract:
    """Canonical authority-contract record."""

    name: str
    owner: str
    owner_path: str
    realization_paths: Tuple[str, ...]
    derived_paths: Tuple[str, ...]
    exception_policy: str
    notes: str
