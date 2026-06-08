"""OpenSpec archive directory identity helpers.

Responsibility: normalize canonical OpenSpec archive directory names.
Usage: import from OpenSpec archive wrapper and archive-layout validation surfaces.
Boundary: directory-name identity only; file movement and artifact validation stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import date

# ============================================================================
# Types and Constants
# ============================================================================

_ARCHIVE_DIR_RE = re.compile(
    r'^(?P<prefix>\d{4}-\d{2}-\d{2})-(?P<slug>[A-Za-z0-9][A-Za-z0-9._-]*)$'
)
_COMPACT_DATE_SEGMENT_RE = re.compile(r'^(?:19|20)\d{6}$')

# ============================================================================
# Public API
# ============================================================================


def canonical_archive_dir_name(name: str) -> str:
    """Return the canonical archive directory name for one archive child name."""
    match = _ARCHIVE_DIR_RE.fullmatch(name)
    if match is None:
        return name
    slug = match.group('slug')
    canonical_slug = canonical_archive_slug(slug)
    if canonical_slug == slug:
        return name
    return f'{match.group("prefix")}-{canonical_slug}'


def canonical_archive_slug(slug: str) -> str:
    """Remove redundant compact date segments from an archive slug."""
    segments = slug.split('-')
    retained = tuple(segment for segment in segments if not _is_compact_date_segment(segment))
    if len(retained) == len(segments) or not retained:
        return slug
    return '-'.join(retained)


# ============================================================================
# Private Helpers
# ============================================================================


def _is_compact_date_segment(segment: str) -> bool:
    if _COMPACT_DATE_SEGMENT_RE.fullmatch(segment) is None:
        return False
    try:
        date(int(segment[:4]), int(segment[4:6]), int(segment[6:]))
    except ValueError:
        return False
    return True
