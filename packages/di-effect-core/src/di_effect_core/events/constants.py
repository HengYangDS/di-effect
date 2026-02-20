"""Event severity and schema constants.

Responsibility: Centralize event constant values so behavior stays consistent.
Usage: Import constants for event payloads.
Boundary: No event construction.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'EVENT_SCHEMA_VERSION',
    'SEVERITY_ERROR',
    'SEVERITY_INFO',
    'SEVERITY_WARNING',
]

# ============================================================================
# Types and Constants
# ============================================================================

SEVERITY_INFO = 'info'
SEVERITY_WARNING = 'warning'
SEVERITY_ERROR = 'error'
EVENT_SCHEMA_VERSION = 1
