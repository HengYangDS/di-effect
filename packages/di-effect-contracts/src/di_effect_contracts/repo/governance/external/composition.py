"""External governance profile composition.

Responsibility: compose external governance profile contracts into transition runtime profiles.
Usage: import from governance surfaces before invoking transition runtime planning.
Boundary: profile projection only; no project scanning, command execution, proof IO, or persistence.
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
from di_effect_contracts.repo.governance.external.evidence import EvidenceSink
from di_effect_contracts.repo.governance.external.policy import PolicyProfile
from di_effect_contracts.repo.governance.external.project import ProjectProfile
from di_effect_contracts.repo.governance.external.proof import ProofProfile
from di_effect_contracts.repo.governance.external.subjects import SubjectMap
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionProfile
from di_effect_contracts.repo.transitions.runtime.context.profiles import build_transition_profile
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ExternalGovernanceProfile:
    """Composite external governance profile ready for transition-profile projection."""

    project: ProjectProfile
    subjects: SubjectMap = field(factory=SubjectMap)
    policy: PolicyProfile = field(factory=PolicyProfile)
    proof: ProofProfile = field(factory=ProofProfile)
    evidence_sink: EvidenceSink = field(factory=EvidenceSink)
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)


def build_external_governance_profile(
    *,
    project: ProjectProfile,
    subjects: Optional[SubjectMap] = None,
    policy: Optional[PolicyProfile] = None,
    proof: Optional[ProofProfile] = None,
    evidence_sink: Optional[EvidenceSink] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> ExternalGovernanceProfile:
    """Build one composite external governance profile."""
    return ExternalGovernanceProfile(
        project=project,
        subjects=subjects or SubjectMap(),
        policy=policy or PolicyProfile(),
        proof=proof or ProofProfile(),
        evidence_sink=evidence_sink or EvidenceSink(),
        metadata=metadata or {},
    )


def build_external_transition_profile(
    profile: ExternalGovernanceProfile,
    *,
    metadata: Optional[Mapping[str, object]] = None,
) -> TransitionProfile:
    """Project an external governance profile into a transition runtime profile."""
    merged_metadata = _transition_profile_metadata(profile)
    if metadata:
        merged_metadata.update(metadata)
    return build_transition_profile(
        profile_id=profile.project.profile_id,
        rail='governance',
        mode=profile.policy.mode,
        root_refs=profile.project.root_refs,
        subject_refs=profile.subjects.subject_ids,
        proof_set_ids=profile.proof.proof_set_ids,
        command_refs=_merge_tokens(profile.project.command_surfaces, profile.proof.commands),
        evidence_sink_refs=_evidence_sink_refs(profile.evidence_sink),
        allowed_interventions=profile.policy.allowed_interventions,
        metadata=merged_metadata,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _transition_profile_metadata(profile: ExternalGovernanceProfile) -> dict:
    payload = profile.metadata.to_dict()
    payload.update(
        {
            'external.repo_kind': profile.project.repo_kind,
            'external.language_constraints': profile.project.language_constraints,
            'external.owner_refs': profile.subjects.owner_refs,
            'external.owner_surfaces': profile.subjects.owner_surfaces,
            'external.changed_scope_strategy': profile.proof.changed_scope_strategy,
            'external.evidence_sink_id': profile.evidence_sink.sink_id,
            'external.evidence_sink_kind': profile.evidence_sink.kind,
        }
    )
    return payload


def _evidence_sink_refs(sink: EvidenceSink) -> Tuple[str, ...]:
    refs = normalize_transition_runtime_tokens(sink.refs)
    return refs or (sink.sink_id,)


def _merge_tokens(*rows: object) -> Tuple[str, ...]:
    values = []
    seen = set()
    for row in rows:
        for token in normalize_transition_runtime_tokens(row):
            if token in seen:
                continue
            seen.add(token)
            values.append(token)
    return tuple(values)
