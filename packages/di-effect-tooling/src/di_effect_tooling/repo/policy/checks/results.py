"""Shared result objects for repository policy checks.

Responsibility: carry resolved policy-check issues and scope notices across runtime and CLI owners.
Usage: return from scoped policy check collectors consumed by ``ScopedIssueCheck``.
Boundary: immutable result shape only; scope resolution, scanning, and terminal reporting stay with
their semantic owners.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ScopedIssueResult:
    """Resolved scoped issue-check data for one policy run."""

    scope_paths: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    issues: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    scope_notice: Optional[str] = None
