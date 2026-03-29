"""Target models for section-governance tooling.

Responsibility: hold immutable candidate-target models shared by section-governance tooling.
Usage: imported by repo helpers and check scripts that resolve governed file candidates.
Boundary: data-model definitions only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = ['CandidateFile']

# ============================================================================
# Public API
# ============================================================================


@frozen
class CandidateFile:
    """Resolved candidate path with stable repo-relative identity.

    Attributes:
        path (Path): Absolute candidate file path.
        rel_path (str): Normalized repository-relative file path.
    """

    path: Path
    rel_path: str
