"""Shared OpenSpec proposal capability metadata validation helpers.

Responsibility: Validate proposal capability-bullet metadata against the live schema contract.
Usage: Import from repo-local OpenSpec checks or other proposal contract consumers.
Boundary: Pure string validation only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MODIFIED_CAPABILITIES_SECTION',
    'NEW_CAPABILITIES_SECTION',
    'validate_proposal_capability_metadata',
]

# ============================================================================
# Types and Constants
# ============================================================================

NEW_CAPABILITIES_SECTION = 'New Capabilities'
MODIFIED_CAPABILITIES_SECTION = 'Modified Capabilities'

_PRIMARY_INVARIANT_RE = re.compile(
    r'primary invariant\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
_REASON_RE = re.compile(
    r'reason\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
_CHANGE_RE = re.compile(
    r'change\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
_VIA_RE = re.compile(
    r'via\s*=\s*`?(?P<value>[a-z0-9][a-z0-9-]*)`?(?:\s*;|$)',
    re.IGNORECASE,
)

# ============================================================================
# Public API
# ============================================================================


def validate_proposal_capability_metadata(
    *,
    section: str,
    capability: str,
    metadata: str,
    allow_legacy_via: bool = False,
) -> Tuple[str, ...]:
    """Validate structured metadata for one proposal capability bullet.

    Args:
        section (str): Proposal section title.
        capability (str): Capability name from the proposal bullet.
        metadata (str): Metadata clause text after the bullet colon.
        allow_legacy_via (bool): When True, suppress active-change rejection of `via=`.

    Returns:
        Tuple[str, ...]: Validation issues for the supplied bullet.
    """
    errors = []
    metadata_text = str(metadata or '').strip()
    if not metadata_text:
        errors.append(f'capability `{capability}` missing required metadata after colon')
        return tuple(errors)
    if section == NEW_CAPABILITIES_SECTION:
        if _PRIMARY_INVARIANT_RE.search(metadata_text) is None:
            errors.append(f'new capability `{capability}` missing `primary invariant=` metadata')
        if _REASON_RE.search(metadata_text) is None:
            errors.append(f'new capability `{capability}` missing `reason=` metadata')
    if section == MODIFIED_CAPABILITIES_SECTION:
        if _CHANGE_RE.search(metadata_text) is None:
            errors.append(f'modified capability `{capability}` missing `change=` metadata')
        if not allow_legacy_via and _VIA_RE.search(metadata_text) is not None:
            errors.append(
                f'modified capability `{capability}` uses legacy `via=` metadata; '
                'route active changes directly by live capability name'
            )
    return tuple(errors)
