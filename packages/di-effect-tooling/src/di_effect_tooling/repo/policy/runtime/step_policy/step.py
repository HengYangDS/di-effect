"""Repo-policy runtime step contract.

Responsibility: bind step identity to fast env, PYTHONPATH policy, preflight, and Result contracts.
Usage: import from policy registry and execution environment shaping.
Boundary: step contract shape only; registry declaration data lives in registry.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.policy.runtime.step_policy.preflight import PolicyRuntimePreflightPolicy
from di_effect_tooling.repo.policy.runtime.step_policy.result import PolicyRuntimeResultContract

# ============================================================================
# Public API
# ============================================================================


@frozen
class PolicyRuntimeStepPolicy:
    """Declared runtime semantics for one policy step identity."""

    step_id: str
    fast_env: Tuple[Tuple[str, str], ...] = ()
    clear_pythonpath: bool = False
    parallel_resource: str = 'standard'
    preflight: Optional[PolicyRuntimePreflightPolicy] = None
    result: Optional[PolicyRuntimeResultContract] = None
