"""Sequence validation-suite rule model.

Responsibility: define ordered-sequence rule declarations for mapping payload fields.
Usage: import from validation-suite declarations that pin required command ordering.
Boundary: data model only; no validation execution or policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class FirstItemRule:
    """Required first-item contract for one sequence field."""

    payload_key: str
    label: str
    field: str
    expected_item: object
