"""Placeholder marker helpers for work-tracking env values.

Responsibility: Detect generic and provider-specific placeholder-shaped env values.
Usage: Import from provider and runtime layers when validating env readiness.
Boundary: Pure string helpers only; no filesystem or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

# ============================================================================
# Types and Constants
# ============================================================================

_GENERIC_PLACEHOLDER_MARKERS = (
    '__set_me__',
    'change_me',
    'changeme',
    'replace_me',
    'your_token_here',
    '<token>',
    'your_',
)
_PROVIDER_PLACEHOLDER_MARKERS = (
    *_GENERIC_PLACEHOLDER_MARKERS,
    'replace',
    'example.com',
)

# ============================================================================
# Public API
# ============================================================================


def is_generic_placeholder_value(raw: str) -> bool:
    """Return whether one env value is empty or still generic-placeholder shaped."""
    return _matches_placeholder_markers(raw, _GENERIC_PLACEHOLDER_MARKERS)


def is_placeholder_value(raw: str) -> bool:
    """Return whether one env value is empty or still provider-placeholder shaped."""
    return _matches_placeholder_markers(raw, _PROVIDER_PLACEHOLDER_MARKERS)


# ============================================================================
# Private Helpers
# ============================================================================


def _matches_placeholder_markers(raw: str, markers: Sequence[str]) -> bool:
    token = str(raw or '').strip().lower()
    if not token:
        return True
    return any(str(marker).strip().lower() in token for marker in markers)
