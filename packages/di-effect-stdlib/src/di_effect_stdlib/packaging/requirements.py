"""Requirement parsing helpers.

Responsibility: Normalize requirement strings for tooling use.
Usage: Use parse_requirement_name when inspecting requirement specs.
Boundary: No dependency resolution or I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'parse_requirement_name',
]

# ============================================================================
# Public API
# ============================================================================


def parse_requirement_name(requirement: str) -> Optional[str]:
    """Return the normalized name for a requirement spec.

    Args:
        requirement (str): Requirement spec string.

    Returns:
        Optional[str]: Normalized name or None when missing.
    """
    base = requirement.split(';', 1)[0].strip()
    if not base:
        return None
    name = base.split('[', 1)[0].strip()
    if ' @ ' in name:
        name = name.split(' @ ', 1)[0].strip()
    for sep in ('==', '>=', '<=', '!=', '~=', '<', '>'):
        if sep in name:
            name = name.split(sep, 1)[0].strip()
            break
    return name.lower() if name else None
