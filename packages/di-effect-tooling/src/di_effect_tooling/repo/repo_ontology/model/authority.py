"""Authority records for the RepoOS model.

Responsibility: Define canonical authority declarations for RepoOS metadata.
Usage: Import from RepoOS loaders, validators, and renderers that operate on authority rows.
Boundary: Frozen record declarations only; no validation or file access.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class RepoAuthorityContract:
    """Canonical authority-contract record."""

    name: str
    owner: str
    owner_path: str
    realization_paths: tuple[str, ...]
    derived_paths: tuple[str, ...]
    exception_policy: str
    notes: str
