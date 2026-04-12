"""Shared OpenSpec proposal capability metadata validation helpers.

Responsibility: Validate proposal capability-bullet metadata against the live schema contract.
Usage: Import from repo-local OpenSpec checks or other proposal contract consumers.
Boundary: Pure string validation only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Optional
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
_SUBJECT_RE = re.compile(
    r'subject\s*=\s*`?(?P<value>[a-z0-9][a-z0-9._/-]*)`?(?:\s*;|$)',
    re.IGNORECASE,
)
_REUSE_TOKEN_RE = re.compile(
    r'reuse\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
_VIA_RE = re.compile(
    r'via\s*=\s*`?(?P<value>[a-z0-9][a-z0-9-]*)`?(?:\s*;|$)',
    re.IGNORECASE,
)
_ALLOWED_REUSE_DECISIONS = {'reuse', 'extend', 'extract', 'new'}

# ============================================================================
# Public API
# ============================================================================


def validate_proposal_capability_metadata(
    *,
    section: str,
    capability: str,
    metadata: str,
) -> Tuple[str, ...]:
    """Validate structured metadata for one proposal capability bullet.

    Args:
        section (str): Proposal section title.
        capability (str): Capability name from the proposal bullet.
        metadata (str): Metadata clause text after the bullet colon.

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
    if _SUBJECT_RE.search(metadata_text) is None:
        errors.append(f'capability `{capability}` missing `subject=` metadata')
    errors.extend(
        _reuse_metadata_issues(
            section=section,
            capability=capability,
            metadata=metadata_text,
        )
    )
    if section == MODIFIED_CAPABILITIES_SECTION:
        if _CHANGE_RE.search(metadata_text) is None:
            errors.append(f'modified capability `{capability}` missing `change=` metadata')
        if _VIA_RE.search(metadata_text) is not None:
            errors.append(
                f'modified capability `{capability}` uses legacy `via=` metadata; '
                'route active changes directly by live capability name'
            )
    return tuple(errors)


def _reuse_value(metadata_text: str) -> Optional[str]:
    """Return normalized reuse-decision metadata when present."""
    match = _REUSE_TOKEN_RE.search(metadata_text)
    if match is None:
        return None
    value = str(match.group('value') or '').strip().lower()
    return value or None


def _reuse_metadata_issues(
    *,
    section: str,
    capability: str,
    metadata: str,
) -> Tuple[str, ...]:
    """Return validation issues for one `reuse=` metadata clause."""
    reuse_value = _reuse_value(metadata)
    if reuse_value is None:
        return (f'capability `{capability}` missing `reuse=` metadata',)
    if reuse_value not in _ALLOWED_REUSE_DECISIONS:
        return (
            'capability `{0}` has invalid `reuse=` metadata `{1}`; expected one of reuse, extend, extract, new'.format(
                capability,
                reuse_value,
            ),
        )
    if section == NEW_CAPABILITIES_SECTION and reuse_value == 'reuse':
        return (
            f'new capability `{capability}` uses contradictory `reuse=reuse`; '
            'route it through Modified Capabilities or declare an extracting/new owner',
        )
    if section == MODIFIED_CAPABILITIES_SECTION and reuse_value == 'new':
        return (
            f'modified capability `{capability}` uses contradictory `reuse=new`; '
            'new owner creation belongs in New Capabilities',
        )
    return ()
