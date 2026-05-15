"""Transition runtime run contracts.

Responsibility: define execution records for transition plans.
Usage: import from transition runners before evidence and outcome publication.
Boundary: run value construction only; no backend execution or IO.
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

from .evidence import EvidenceBundle
from .fields import DEFAULT_RUN_STATUS
from .normalization import normalize_transition_runtime_status
from .normalization import normalize_transition_runtime_text
from .normalization import normalize_transition_runtime_tokens
from .plans import TransitionPlan

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransitionRun:
    """Runtime execution record for one transition plan."""

    run_id: str
    plan: TransitionPlan
    status: str = DEFAULT_RUN_STATUS
    backend_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    evidence_bundle: Optional[EvidenceBundle] = None
    started_at: str = ''
    finished_at: str = ''
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize run fields and derive a stable id when omitted."""
        status = normalize_transition_runtime_status(self.status, default=DEFAULT_RUN_STATUS)
        run_id = normalize_transition_runtime_text(self.run_id)
        if not run_id:
            run_id = build_transition_run_id(self.plan.plan_id)
        object.__setattr__(self, 'run_id', run_id)
        object.__setattr__(self, 'status', status)
        object.__setattr__(self, 'started_at', normalize_transition_runtime_text(self.started_at))
        object.__setattr__(self, 'finished_at', normalize_transition_runtime_text(self.finished_at))


def build_transition_run(
    *,
    run_id: str = '',
    plan: TransitionPlan,
    status: str = DEFAULT_RUN_STATUS,
    backend_refs: object = None,
    evidence_bundle: Optional[EvidenceBundle] = None,
    started_at: str = '',
    finished_at: str = '',
    metadata: Optional[Mapping[str, object]] = None,
) -> TransitionRun:
    """Build one normalized transition run."""
    return TransitionRun(
        run_id=run_id,
        plan=plan,
        status=status,
        backend_refs=backend_refs or (),
        evidence_bundle=evidence_bundle,
        started_at=started_at,
        finished_at=finished_at,
        metadata=metadata or {},
    )


def build_transition_run_id(plan_id: str) -> str:
    """Build a stable transition run id."""
    plan_token = normalize_transition_runtime_text(plan_id) or 'plan.transition.unresolved'
    return 'run.{}'.format(plan_token)
