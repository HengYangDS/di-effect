"""Alignment validation-suite rule model.

Responsibility: define target-vs-reference alignment rule declarations for mapping payloads.
Usage: import from validation-suite declarations that require surfaces to mirror policy values.
Boundary: data model only; no validation execution or policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class AlignmentRule:
    """Target-payload alignment contract against one reference payload."""

    reference_key: str
    target_key: str
    reference_label: str
    target_label: str
    keys: Sequence[str]
