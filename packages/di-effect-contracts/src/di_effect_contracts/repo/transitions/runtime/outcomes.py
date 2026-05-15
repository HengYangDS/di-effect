"""Transition runtime outcome contracts.

Responsibility: define Chronicle-ready transition outcomes.
Usage: import from runtime publishers after run and evidence construction.
Boundary: outcome value construction only; no Chronicle writing or projection IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend

from .evidence import EvidenceBundle
from .fields import DEFAULT_OUTCOME_STATUS
from .normalization import normalize_transition_runtime_status
from .normalization import normalize_transition_runtime_text
from .runs import TransitionRun

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransitionOutcome:
    """Chronicle-ready transition outcome."""

    run: TransitionRun
    status: str = DEFAULT_OUTCOME_STATUS
    evidence_bundle: Optional[EvidenceBundle] = None
    chronicle_event: 'MapBackend' = field(factory=map_backend, converter=map_backend)
    notes: str = ''
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize outcome fields and default evidence from the run."""
        status = normalize_transition_runtime_status(self.status, default=DEFAULT_OUTCOME_STATUS)
        evidence_bundle = self.evidence_bundle or self.run.evidence_bundle
        object.__setattr__(self, 'status', status)
        object.__setattr__(self, 'evidence_bundle', evidence_bundle)
        object.__setattr__(self, 'notes', normalize_transition_runtime_text(self.notes))


def build_transition_outcome(
    *,
    run: TransitionRun,
    status: str = DEFAULT_OUTCOME_STATUS,
    evidence_bundle: Optional[EvidenceBundle] = None,
    chronicle_event: Optional[Mapping[str, object]] = None,
    notes: str = '',
    metadata: Optional[Mapping[str, object]] = None,
) -> TransitionOutcome:
    """Build one Chronicle-ready transition outcome."""
    return TransitionOutcome(
        run=run,
        status=status,
        evidence_bundle=evidence_bundle,
        chronicle_event=chronicle_event or {},
        notes=notes,
        metadata=metadata or {},
    )
