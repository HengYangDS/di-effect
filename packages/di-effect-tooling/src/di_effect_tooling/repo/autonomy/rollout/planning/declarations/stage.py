"""Autonomy rollout stage declaration helpers.

Responsibility: create declarative rollout stage specs with stable defaults.
Usage: use stage(...) in rollout plan declarations.
Boundary: declaration construction only; projection modules turn specs into command rows.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.autonomy.rollout.planning.primitives.model import StageCommandSpec

# ============================================================================
# Public API
# ============================================================================


def stage(
    kind: str,
    target: str,
    *args: str,
    args_by_mode: Optional[Mapping[str, Sequence[str]]] = None,
) -> StageCommandSpec:
    """Build one rollout stage command spec."""
    return StageCommandSpec(kind, target, args=args, args_by_mode=args_by_mode)
