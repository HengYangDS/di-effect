"""Expected-value validation-suite rule model.

Responsibility: define expected key/value rule declarations for mapping payloads.
Usage: import from validation-suite declarations that pin canonical payload values.
Boundary: data model only; no validation execution or policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ExpectedValueRule:
    """Expected key/value contract for one payload."""

    payload_key: str
    expected: Mapping[str, object]
    label: str
