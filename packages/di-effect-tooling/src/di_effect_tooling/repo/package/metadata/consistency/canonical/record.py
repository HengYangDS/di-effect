"""Canonical package metadata records.

Responsibility: define typed canonical metadata state used during repo-wide package comparisons.
Usage: import from metadata consistency helpers and focused tests.
Boundary: canonical metadata records only; no comparison or normalization logic.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class CanonicalPackageMetadata:
    """Canonical package metadata used for repo-wide consistency checks."""

    project: dict[str, object]
    version: object
    requires: object
    license_value: object
    readme_value: tuple[str, str | None, str | None] | None
    authors_value: tuple[tuple[str, str], ...]
    build_value: tuple[tuple[str, ...], str | None]
