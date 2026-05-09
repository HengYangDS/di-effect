"""Convergence-volume budget contract.

Responsibility: define immutable budget inputs for convergence-volume checks.
Usage: import `ConvergenceBudget` from CLI and issue-evaluation tests.
Boundary: data contract only; no git inspection, reporting, or command-plane registration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ConvergenceBudget:
    """Convergence-volume budget values."""

    strict: bool = False
    max_net_lines: Optional[int] = None
    max_changed_files: Optional[int] = None
    max_owner_net_lines: Optional[int] = None
