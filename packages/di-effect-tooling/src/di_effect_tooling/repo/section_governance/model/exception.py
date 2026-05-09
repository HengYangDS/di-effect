"""Section-governance exception model.

Responsibility: hold immutable exception entries used to suppress governed findings.
Usage: imported by section-governance policy loaders and runtime exception filters.
Boundary: data-model definitions only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Exceptions
# ============================================================================


@frozen
class SectionException:
    """Scoped exception entry for section governance."""

    path: str
    owner: str
    reason: str
    expires_on: date
    profiles: Tuple[str, ...]
    rules: Tuple[str, ...]
