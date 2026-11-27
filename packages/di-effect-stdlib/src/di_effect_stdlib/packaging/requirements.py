"""Requirement parsing helpers.

Responsibility: Normalize requirement strings for tooling use.
Usage: Use parse_requirement_name when inspecting requirement specs.
Boundary: No dependency resolution or I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from packaging.requirements import InvalidRequirement
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

# ============================================================================
# Public API
# ============================================================================


def parse_requirement_name(requirement: str) -> str | None:
    """Return the canonical distribution name, or None for invalid input."""
    try:
        return canonicalize_name(Requirement(requirement).name)
    except InvalidRequirement:
        return None
