"""Documentation naming policy data model.

Responsibility: define structured policy exception records for documentation naming governance.
Usage: import from doc naming policy loading and tests.
Boundary: model shape only; normalization and loading live in siblings.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class DocNamingExceptionEntry:
    """One structured doc naming exception entry."""

    value: str
    owner: str
    reason: str
    expires_on: date
