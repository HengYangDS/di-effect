"""Metadata policy requirement helpers.

Responsibility: Provide reusable requirement helpers for metadata policy checks.
Usage: Import from metadata policy validators to enforce conditional field requirements.
Boundary: Shared validation helpers only; policy orchestration lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_core.diagnostics.validation import issue
from di_effect_data.metadata.validation.issue_levels import LEVEL_ERROR

# ============================================================================
# Public API
# ============================================================================


def as_int_value(value: object) -> Optional[int]:
    """Return an int when value is a non-bool int."""
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def require_when(
    metadata: Mapping[str, object],
    issues: list,
    *,
    key: str,
    condition: bool,
    message: str,
) -> None:
    """Append an error issue when a key is required but missing."""
    if condition and not metadata.get(key):
        issues.append(issue(level=LEVEL_ERROR, message=message, key=key))


def require_any_when(
    metadata: Mapping[str, object],
    issues: list,
    *,
    keys: Tuple[str, ...],
    condition: bool,
    message: str,
    issue_key: str,
) -> None:
    """Append an error issue when no key in a set is present."""
    if condition and not any(metadata.get(key) for key in keys):
        issues.append(issue(level=LEVEL_ERROR, message=message, key=issue_key))


def require_positive_int(
    metadata: Mapping[str, object],
    issues: list,
    *,
    key: str,
    message: str,
) -> None:
    """Append an error issue when a value must be positive."""
    if key in metadata:
        value = metadata.get(key)
        int_value = as_int_value(value)
        if int_value is not None and int_value <= 0:
            issues.append(issue(level=LEVEL_ERROR, message=message, key=key))
