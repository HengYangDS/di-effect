"""Result predicate helpers.

Responsibility: Provide lightweight Result predicates so call sites stay consistent.
Usage: Use for Result outcome inspection.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Public API
# ============================================================================


def is_result_instance(value: object) -> bool:
    """Return True if the value is a Result outcome instance."""
    return type(value) in (Success, Failure)
