"""Target models for section-governance tooling.

Responsibility: hold immutable candidate-target models shared by section-governance tooling.
Usage: imported by repo helpers and check scripts that resolve governed file candidates.
Boundary: data-model definitions only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class CandidateFile:
    """Resolved candidate path with stable repo-relative identity."""

    path: Path
    rel_path: str
