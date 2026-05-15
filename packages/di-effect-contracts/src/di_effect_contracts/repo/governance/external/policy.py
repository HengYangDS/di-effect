"""External governance policy-profile contracts.

Responsibility: model external governance mode and allowed interventions.
Usage: import from external governance composition before projecting to transition profiles.
Boundary: policy normalization only; no runtime authorization, mutation, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_mode,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class PolicyProfile:
    """External project governance mode and intervention policy."""

    mode: str = 'observe'
    allowed_interventions: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize policy mode and intervention tokens."""
        object.__setattr__(self, 'mode', normalize_transition_runtime_mode(self.mode))
        object.__setattr__(
            self,
            'allowed_interventions',
            tuple(token.lower() for token in self.allowed_interventions),
        )


def build_policy_profile(
    *,
    mode: str = 'observe',
    allowed_interventions: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> PolicyProfile:
    """Build one external governance policy profile."""
    return PolicyProfile(
        mode=mode,
        allowed_interventions=allowed_interventions or (),
        metadata=metadata or {},
    )
