"""Release-doc changelog helpers for package deployment metadata.

Responsibility: extract release-specific changelog sections for release-doc validation and script flows.
Usage: import from release-doc support modules or release script kernels that need one changelog release section.
Boundary: changelog section extraction only; package-impact parsing and contract composition live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

from .config import CHANGELOG_RELEASE_HEADING_RE

# ============================================================================
# Public API
# ============================================================================


def extract_changelog_release_section(text: str, version: str) -> Optional[str]:
    """Return one changelog release section body for the requested version."""
    target_heading = f'## [{version}]'
    current: List[str] = []
    collecting = False
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith(target_heading):
            collecting = True
            continue
        if collecting and CHANGELOG_RELEASE_HEADING_RE.match(line):
            break
        if collecting:
            current.append(raw_line)
    if not collecting:
        return None
    return '\n'.join(current)
