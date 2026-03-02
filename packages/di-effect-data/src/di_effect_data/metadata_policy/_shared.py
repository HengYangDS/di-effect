"""Shared helpers for metadata policy validation.

Responsibility: Provide internal guard helpers for metadata policy checks.
Usage: Imported by metadata_policy steps to validate required fields.
Boundary: Internal to di_effect_data.metadata_policy.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_core.diagnostics.validation import issue
from di_effect_data.metadata_registry.constants import LEVEL_ERROR

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _as_int_value(value: object) -> Optional[int]:
    """Return an int when value is a non-bool int.

    Args:
        value (object): Value to inspect.

    Returns:
        Optional[int]: int when value is a non-bool int; otherwise None.

    Notes:
        Private helper.
    """
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def _is_int_value(value: object) -> bool:
    """Return True when value is a non-bool int.

    Args:
        value (object): Value to inspect.

    Returns:
        bool: True when value is an int but not a bool.

    Notes:
        Private helper.
    """
    return _as_int_value(value) is not None


def _require_when(
    metadata: Mapping[str, object],
    issues: list,
    *,
    key: str,
    condition: bool,
    message: str,
) -> None:
    """Append an error issue when a key is required but missing.

    Args:
        metadata (Mapping[str, object]): Metadata to inspect.
        issues (list): Issue list to append to.
        key (str): Metadata key to require.
        condition (bool): Whether the requirement applies.
        message (str): Error message for the issue.

    Notes:
        Private helper.
    """
    if condition and not metadata.get(key):
        issues.append(issue(level=LEVEL_ERROR, message=message, key=key))


def _require_any_when(
    metadata: Mapping[str, object],
    issues: list,
    *,
    keys: Tuple[str, ...],
    condition: bool,
    message: str,
    issue_key: str,
) -> None:
    """Append an error issue when no key in a set is present.

    Args:
        metadata (Mapping[str, object]): Metadata to inspect.
        issues (list): Issue list to append to.
        keys (Tuple[str, ...]): Candidate keys where at least one must be present.
        condition (bool): Whether the requirement applies.
        message (str): Error message for the issue.
        issue_key (str): Key recorded on the issue.

    Notes:
        Private helper.
    """
    if condition and not any(metadata.get(key) for key in keys):
        issues.append(issue(level=LEVEL_ERROR, message=message, key=issue_key))


def _require_positive_int(
    metadata: Mapping[str, object],
    issues: list,
    *,
    key: str,
    message: str,
) -> None:
    """Append an error issue when a value must be positive.

    Args:
        metadata (Mapping[str, object]): Metadata to inspect.
        issues (list): Issue list to append to.
        key (str): Metadata key to check.
        message (str): Error message for the issue.

    Notes:
        Private helper.
    """
    if key in metadata:
        value = metadata.get(key)
        int_value = _as_int_value(value)
        if int_value is not None and int_value <= 0:
            issues.append(issue(level=LEVEL_ERROR, message=message, key=key))
