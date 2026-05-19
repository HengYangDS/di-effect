"""Result models for section-governance tooling.

Responsibility: hold immutable per-file result models shared by section-governance tooling.
Usage: imported by analysis, exception, reporting, and CLI orchestration layers.
Boundary: data-model definitions only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class FileResult:
    """Per-file section-governance evaluation result."""

    path: str
    profile: str
    section_blocks: int
    issues: tuple[str, ...]
    issue_codes: tuple[str, ...] = ()
    updated: bool = False
    would_update: bool = False
    suppressed_issues: int = 0
