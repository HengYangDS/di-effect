"""Timestamp helpers for workflow scripts.

Responsibility: Provide canonical UTC timestamp formatting helpers for workflow scripts.
Usage: Reuse in maintenance/check scripts that need stable UTC output.
Boundary: Pure timestamp formatting only.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone

# ============================================================================
# Exports
# ============================================================================

__all__ = ['utc_now_timestamp']


def utc_now_timestamp() -> str:
    """Return the current UTC timestamp in canonical format.

    Returns:
        str: UTC timestamp in ``YYYY-MM-DDTHH:MM:SSZ`` format.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
