"""Process command row helpers.

Responsibility: normalize declarative command rows for CI, rollout, and probe plans.
Usage: import when building data rows that contain a command plus serializable metadata.
Boundary: row shaping only; command construction, rendering, and execution stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from typing import Dict
from typing import Sequence

# ============================================================================
# Types and Constants
# ============================================================================

_ROW_SEQUENCE_FIELDS = frozenset({'expected_exit_codes', 'retry_on_substrings'})

# ============================================================================
# Public API
# ============================================================================


def build_command_row(command: Sequence[str], **metadata: object) -> Dict[str, object]:
    """Build one normalized declarative command row."""
    return {
        'command': list(command),
        **{
            key: list(value)
            if key in _ROW_SEQUENCE_FIELDS
            and isinstance(value, Iterable)
            and not isinstance(value, (str, bytes))
            else value
            for key, value in metadata.items()
            if value is not None
        },
    }
