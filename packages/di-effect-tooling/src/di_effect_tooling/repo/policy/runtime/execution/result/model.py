"""Canonical policy step Result payload model.

Responsibility: define immutable success/failure payloads for repo-policy step execution.
Usage: import from execution control, reprobe, timing, and Result projection modules.
Boundary: payload shape only; construction, accessors, and event emission live in siblings.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Union

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PolicyStepSuccess:
    """Successful repo-policy step outcome."""

    step_id: str
    label: str
    seconds: float
    exit_code: int = 0
    outcome: str = 'executed'
    cached: bool = False
    reprobe_state: str = 'not_requested'


@frozen
class PolicyStepFailure:
    """Failed repo-policy step outcome."""

    step_id: str
    label: str
    seconds: float
    exit_code: int
    outcome: str = 'failed'
    cached: bool = False
    reprobe_state: str = 'not_requested'


# ============================================================================
# Module State
# ============================================================================

PolicyStepPayload = Union[PolicyStepFailure, PolicyStepSuccess]
