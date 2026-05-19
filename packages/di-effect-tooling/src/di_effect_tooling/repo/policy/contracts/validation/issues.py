"""Validation issue projection helpers for policy contracts.

Responsibility: project core validation reports into stable policy-check message surfaces.
Usage: import from focused policy contract validation modules.
Boundary: pure diagnostics projection only; no filesystem, policy loading, or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

from di_effect_core.diagnostics.validation import ValidationIssue

# ============================================================================
# Public API
# ============================================================================


def issue_messages(issues: Iterable[ValidationIssue]) -> list[str]:
    """Return stable string messages for core validation issues."""
    return [item.message for item in issues]
