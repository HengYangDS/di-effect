"""Canonical package metadata records.

Responsibility: define typed canonical metadata state used during repo-wide package comparisons.
Usage: import from metadata consistency helpers and focused tests.
Boundary: canonical metadata records only; no comparison or normalization logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class CanonicalPackageMetadata:
    """Canonical package metadata used for repo-wide consistency checks."""

    project: Dict[str, object]
    version: object
    requires: object
    license_value: object
    readme_value: Optional[Tuple[str, Optional[str], Optional[str]]]
    authors_value: Tuple[Tuple[str, str], ...]
    build_value: Tuple[Tuple[str, ...], Optional[str]]
