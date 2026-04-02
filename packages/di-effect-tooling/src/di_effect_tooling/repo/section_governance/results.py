"""Result models for section-governance tooling.

Responsibility: hold immutable per-file result models shared by section-governance tooling.
Usage: imported by analysis, exception, reporting, and CLI orchestration layers.
Boundary: data-model definitions only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = ['FileResult']

# ============================================================================
# Public API
# ============================================================================


@frozen
class FileResult:
    """Per-file section-governance evaluation result.

    Attributes:
        path (str): Repository-relative path for the evaluated file.
        profile (str): Profile name applied during evaluation.
        section_blocks (int): Number of recognized section blocks in the file.
        issues (Tuple[str, ...]): Human-readable policy issues for the file.
        issue_codes (Tuple[str, ...]): Stable machine-readable issue codes.
        updated (bool): Whether the file was rewritten during fix mode.
        would_update (bool): Whether dry-run fix mode would rewrite the file.
        suppressed_issues (int): Number of issues suppressed by the exception registry.
    """

    path: str
    profile: str
    section_blocks: int
    issues: Tuple[str, ...]
    issue_codes: Tuple[str, ...] = ()
    updated: bool = False
    would_update: bool = False
    suppressed_issues: int = 0
