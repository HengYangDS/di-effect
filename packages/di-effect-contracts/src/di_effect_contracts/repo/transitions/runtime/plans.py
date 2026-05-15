"""Transition runtime plan contracts.

Responsibility: define provider-neutral transition plans backed by governed transition contract
maps and optional artifacts.
Usage: import from governance and capability planners before runtime execution.
Boundary: plan value construction only; no runtime execution or proof IO.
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

from .artifacts import TransitionArtifact
from .artifacts import coerce_transition_artifacts
from .fields import DEFAULT_PLAN_MODE
from .fields import DEFAULT_PLAN_STATUS
from .normalization import normalize_transition_contract_map
from .normalization import normalize_transition_runtime_mode
from .normalization import normalize_transition_runtime_status
from .normalization import normalize_transition_runtime_text
from .normalization import normalize_transition_runtime_tokens
from .normalization import transition_contract_id

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransitionPlan:
    """Provider-neutral plan for one transition run."""

    plan_id: str
    transition_contract: 'MapBackend' = field(
        factory=map_backend,
        converter=normalize_transition_contract_map,
    )
    mode: str = DEFAULT_PLAN_MODE
    status: str = DEFAULT_PLAN_STATUS
    profile_id: str = ''
    pack_id: str = ''
    artifacts: Tuple[TransitionArtifact, ...] = field(
        factory=tuple,
        converter=coerce_transition_artifacts,
    )
    proof_set_ids: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize plan text fields and derive a stable id when omitted."""
        transition_id = transition_contract_id(self.transition_contract.to_dict())
        mode = normalize_transition_runtime_mode(self.mode)
        status = normalize_transition_runtime_status(self.status, default=DEFAULT_PLAN_STATUS)
        plan_id = normalize_transition_runtime_text(self.plan_id)
        if not plan_id:
            plan_id = build_transition_plan_id(transition_id, mode=mode)
        object.__setattr__(self, 'plan_id', plan_id)
        object.__setattr__(self, 'mode', mode)
        object.__setattr__(self, 'status', status)
        object.__setattr__(self, 'profile_id', normalize_transition_runtime_text(self.profile_id))
        object.__setattr__(self, 'pack_id', normalize_transition_runtime_text(self.pack_id))


def build_transition_plan(
    *,
    plan_id: str = '',
    transition_contract: Optional[Mapping[str, object]] = None,
    mode: str = DEFAULT_PLAN_MODE,
    status: str = DEFAULT_PLAN_STATUS,
    profile_id: str = '',
    pack_id: str = '',
    artifacts: object = None,
    proof_set_ids: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> TransitionPlan:
    """Build one normalized transition plan."""
    return TransitionPlan(
        plan_id=plan_id,
        transition_contract=transition_contract or {},
        mode=mode,
        status=status,
        profile_id=profile_id,
        pack_id=pack_id,
        artifacts=artifacts or (),
        proof_set_ids=proof_set_ids or (),
        metadata=metadata or {},
    )


def build_transition_plan_id(transition_id: str, *, mode: str = DEFAULT_PLAN_MODE) -> str:
    """Build a stable transition plan id."""
    transition_token = normalize_transition_runtime_text(transition_id) or 'transition.unresolved'
    return 'plan.{}.{}'.format(transition_token, normalize_transition_runtime_mode(mode))
