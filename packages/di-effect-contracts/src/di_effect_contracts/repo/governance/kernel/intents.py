"""Governance-kernel intent contracts.

Responsibility: define provider-neutral requests to plan governed repository transitions.
Usage: import from CLI, MCP, CI, or agent surfaces that create governance planning intents.
Boundary: intent construction only; no subject resolution, planning, IO, or proof selection.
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

from .normalization import DEFAULT_INTENT_STAGE
from .normalization import build_governance_intent_id
from .normalization import normalize_lower_token_tuple
from .normalization import normalize_reuse_decision
from .normalization import normalize_token_tuple

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernanceIntent:
    """Provider-neutral request to plan one governed transition."""

    intent_id: str
    stage: str
    summary: str = ''
    subject_ids: Tuple[str, ...] = field(factory=tuple, converter=normalize_token_tuple)
    requested_verbs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_lower_token_tuple,
    )
    reuse_decision: str = ''
    inscription_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_token_tuple,
    )
    metadata: MapBackend[str, object] = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize intent identifiers."""
        reuse_decision = normalize_reuse_decision(self.reuse_decision)
        object.__setattr__(self, 'intent_id', str(self.intent_id or '').strip())
        object.__setattr__(self, 'stage', str(self.stage or '').strip().lower())
        object.__setattr__(self, 'summary', str(self.summary or '').strip())
        object.__setattr__(self, 'reuse_decision', reuse_decision)


def build_governance_intent(
    *,
    intent_id: str = '',
    stage: str = '',
    summary: str = '',
    subject_ids: object = None,
    requested_verbs: object = None,
    reuse_decision: str = '',
    inscription_refs: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> GovernanceIntent:
    """Build a normalized governance transition intent."""
    stage_token = str(stage or '').strip().lower() or DEFAULT_INTENT_STAGE
    subject_tokens = normalize_token_tuple(subject_ids)
    identifier = str(intent_id or '').strip() or build_governance_intent_id(
        stage_token, subject_tokens
    )
    return GovernanceIntent(
        intent_id=identifier,
        stage=stage_token,
        summary=summary,
        subject_ids=subject_tokens,
        requested_verbs=requested_verbs or (),
        reuse_decision=reuse_decision,
        inscription_refs=inscription_refs or (),
        metadata=metadata or {},
    )
