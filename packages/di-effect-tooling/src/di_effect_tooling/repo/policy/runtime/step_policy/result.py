"""Repo-policy runtime Result contract.

Responsibility: define success/failure/reprobe outcome labels for one policy step identity.
Usage: import from policy Result construction and focused tests.
Boundary: result labels only; execution Result payloads live in execution.result.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PolicyRuntimeResultContract:
    """Declared result semantics for one policy step identity."""

    success_outcome: str = 'executed'
    failure_outcome: str = 'failed'
    reprobe_resolved_outcome: str = 'reprobe_resolved'
