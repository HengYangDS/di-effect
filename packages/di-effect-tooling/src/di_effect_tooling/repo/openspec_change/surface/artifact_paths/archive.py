"""OpenSpec artifact-path archive-layout helpers.

Responsibility: classify and report noncanonical archive bucket layout residue.
Usage: imported by artifact-path inspection and cache helpers.
Boundary: archive bucket discovery only; governed text scanning stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List

# ============================================================================
# Types and Constants
# ============================================================================

_ARCHIVE_BUCKET_RE = re.compile(r'^\d{4}-\d{2}$')

# ============================================================================
# Public API
# ============================================================================


def collect_noncanonical_archive_structure_issues(root: Path) -> List[str]:
    """Return issues for noncanonical monthly archive bucket directories."""
    issues: List[str] = []
    for bucket in _archive_bucket_paths(root):
        rel = bucket.relative_to(root).as_posix()
        issues.append(f'{rel} uses noncanonical OpenSpec archive bucket layout')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _archive_bucket_paths(root: Path) -> List[Path]:
    archive_root = root / 'openspec' / 'changes' / 'archive'
    if not archive_root.is_dir():
        return []
    return sorted(
        bucket
        for bucket in archive_root.iterdir()
        if bucket.is_dir() and _ARCHIVE_BUCKET_RE.match(bucket.name)
    )
