"""Result models for section-governance tooling.

Responsibility: hold immutable per-file result models shared by section-governance tooling.
Usage: imported by analysis, exception, reporting, and CLI orchestration layers.
Boundary: data-model definitions only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class FileResult:
    """Per-file section-governance evaluation result."""

    path: str
    profile: str
    section_blocks: int
    issues: Tuple[str, ...]
    issue_codes: Tuple[str, ...] = ()
    updated: bool = False
    would_update: bool = False
    suppressed_issues: int = 0
