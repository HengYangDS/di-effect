"""Transition runtime evidence contracts.

Responsibility: define replayable evidence bundles emitted by proof, runtime, or capability
execution.
Usage: import from proof publishers, runtime runners, and Chronicle projection surfaces.
Boundary: evidence value construction only; no proof execution or file IO.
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

from .fields import DEFAULT_EVIDENCE_STATUS
from .normalization import normalize_transition_runtime_status
from .normalization import normalize_transition_runtime_text
from .normalization import normalize_transition_runtime_tokens

# ============================================================================
# Public API
# ============================================================================


@frozen
class EvidenceBundle:
    """Replayable evidence emitted by proof, runtime, or capability execution."""

    bundle_id: str
    transition_id: str
    status: str = DEFAULT_EVIDENCE_STATUS
    proof_set_ids: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    artifact_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    evidence_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    replay_commands: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    summary: str = ''
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize evidence text fields and derive a stable id when omitted."""
        transition_id = normalize_transition_runtime_text(self.transition_id)
        status = normalize_transition_runtime_status(
            self.status,
            default=DEFAULT_EVIDENCE_STATUS,
        )
        bundle_id = normalize_transition_runtime_text(self.bundle_id)
        if not bundle_id:
            bundle_id = build_evidence_bundle_id(transition_id, self.proof_set_ids)
        object.__setattr__(self, 'bundle_id', bundle_id)
        object.__setattr__(self, 'transition_id', transition_id)
        object.__setattr__(self, 'status', status)
        object.__setattr__(self, 'summary', normalize_transition_runtime_text(self.summary))


def build_evidence_bundle(
    *,
    bundle_id: str = '',
    transition_id: str,
    status: str = DEFAULT_EVIDENCE_STATUS,
    proof_set_ids: object = None,
    artifact_refs: object = None,
    evidence_refs: object = None,
    replay_commands: object = None,
    summary: str = '',
    metadata: Optional[Mapping[str, object]] = None,
) -> EvidenceBundle:
    """Build one normalized evidence bundle."""
    return EvidenceBundle(
        bundle_id=bundle_id,
        transition_id=transition_id,
        status=status,
        proof_set_ids=proof_set_ids or (),
        artifact_refs=artifact_refs or (),
        evidence_refs=evidence_refs or (),
        replay_commands=replay_commands or (),
        summary=summary,
        metadata=metadata or {},
    )


def build_evidence_bundle_id(transition_id: str, proof_set_ids: object = None) -> str:
    """Build a stable evidence bundle id."""
    suffix = '__'.join(normalize_transition_runtime_tokens(proof_set_ids)) or 'proof'
    transition_token = normalize_transition_runtime_text(transition_id) or 'transition.unresolved'
    return 'evidence.{}.{}'.format(transition_token, suffix)
