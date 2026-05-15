"""External project governance runtime composition.

Responsibility: connect external governance profiles to observe/advise transition planning and
optional runtime adapters.
Usage: import from CLI, MCP, or agent surfaces that govern non-di-effect projects by profile.
Boundary: profile-to-runtime composition only; no built-in project scanning, mutation, proof
execution, evidence persistence, or rollback behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_contracts.repo.governance.external.composition import ExternalGovernanceProfile
from di_effect_contracts.repo.governance.external.composition import (
    build_external_transition_profile,
)
from di_effect_contracts.repo.governance.kernel.errors import GovernanceError
from di_effect_contracts.repo.governance.kernel.intents import GovernanceIntent
from di_effect_contracts.repo.governance.kernel.intents import build_governance_intent
from di_effect_contracts.repo.governance.kernel.subjects import GovernanceSubject
from di_effect_contracts.repo.governance.kernel.subjects import build_governance_subject
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)
from di_effect_contracts.repo.transitions.runtime.outcomes import TransitionOutcome
from di_effect_core.result.base import Result
from di_effect_governance.kernel.adapters.runtime import GovernanceRuntimeAdapters
from di_effect_governance.kernel.effects import GovernanceEffectEnv
from di_effect_governance.kernel.runtime import GovernanceTransitionRuntime
from di_effect_governance.kernel.runtime_plans import build_governance_pack_manifest

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_EXTERNAL_STAGE = 'govern'
_DEFAULT_EXTERNAL_REUSE_DECISION = 'reuse'
_DEFAULT_EXTERNAL_VERBS = ('resolve', 'verify')

# ============================================================================
# Public API
# ============================================================================


@frozen
class ExternalGovernanceSubjectResolver:
    """Profile-backed subject resolver for external project governance planning."""

    profile: ExternalGovernanceProfile
    default_contract_ids: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )

    def resolve_subjects(self, intent: GovernanceIntent) -> Tuple[GovernanceSubject, ...]:
        """Return external subjects that match the intent subject filter."""
        requested_ids = set(intent.subject_ids)
        rows = []
        for subject_id in self.profile.subjects.subject_ids:
            if requested_ids and subject_id not in requested_ids:
                continue
            rows.append(
                build_governance_subject(
                    subject_id=subject_id,
                    owner_surface=_owner_surface_for(subject_id, self.profile),
                    contract_ids=self.default_contract_ids,
                    proof_set_ids=self.profile.proof.proof_set_ids,
                    metadata={
                        'external.profile_id': self.profile.project.profile_id,
                        'external.repo_kind': self.profile.project.repo_kind,
                    },
                )
            )
        return tuple(rows)


def build_external_governance_intent(
    profile: ExternalGovernanceProfile,
    *,
    stage: str = _DEFAULT_EXTERNAL_STAGE,
    subject_ids: object = None,
    requested_verbs: object = None,
    reuse_decision: str = _DEFAULT_EXTERNAL_REUSE_DECISION,
    metadata: Optional[Mapping[str, object]] = None,
) -> GovernanceIntent:
    """Build a governance intent from an external project profile."""
    selected_subject_ids = subject_ids or profile.subjects.subject_ids
    merged_metadata = {
        'external.profile_id': profile.project.profile_id,
        'external.repo_kind': profile.project.repo_kind,
        'external.root_refs': profile.project.root_refs,
    }
    if metadata:
        merged_metadata.update(metadata)
    return build_governance_intent(
        stage=stage,
        subject_ids=selected_subject_ids,
        requested_verbs=requested_verbs or _DEFAULT_EXTERNAL_VERBS,
        reuse_decision=reuse_decision,
        inscription_refs=profile.project.root_refs,
        metadata=merged_metadata,
    )


def build_external_governance_effect_env(
    profile: ExternalGovernanceProfile,
    *,
    contract_ids: object = None,
) -> GovernanceEffectEnv:
    """Build an effect environment backed by one external governance profile."""
    return GovernanceEffectEnv(
        subject_resolver=ExternalGovernanceSubjectResolver(
            profile=profile,
            default_contract_ids=contract_ids or (),
        )
    )


def build_external_governance_runtime(
    profile: ExternalGovernanceProfile,
    *,
    contract_ids: object = None,
    runtime_adapters: Optional[GovernanceRuntimeAdapters] = None,
    replay_commands: object = None,
) -> GovernanceTransitionRuntime:
    """Build an observe/advise runtime for one external governance profile."""
    transition_profile = build_external_transition_profile(profile)
    return GovernanceTransitionRuntime(
        build_external_governance_effect_env(profile, contract_ids=contract_ids),
        profile=transition_profile,
        pack_manifest=build_governance_pack_manifest(
            proof_set_ids=profile.proof.proof_set_ids,
            metadata={'external.profile_id': profile.project.profile_id},
        ),
        runtime_adapters=runtime_adapters,
        replay_commands=replay_commands or profile.proof.commands,
    )


def run_external_governance_profile(
    profile: ExternalGovernanceProfile,
    *,
    mode: str = 'observe',
    stage: str = _DEFAULT_EXTERNAL_STAGE,
    subject_ids: object = None,
    contract_ids: object = None,
    runtime_adapters: Optional[GovernanceRuntimeAdapters] = None,
    replay_commands: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> Result[GovernanceError, TransitionOutcome]:
    """Run the current observe/advise planning envelope for an external project profile."""
    intent = build_external_governance_intent(
        profile,
        stage=stage,
        subject_ids=subject_ids,
        metadata=metadata,
    )
    runtime = build_external_governance_runtime(
        profile,
        contract_ids=contract_ids,
        runtime_adapters=runtime_adapters,
        replay_commands=replay_commands,
    )
    return runtime.run_intent(intent, mode=mode, metadata=metadata)


# ============================================================================
# Private Helpers
# ============================================================================


def _owner_surface_for(subject_id: str, profile: ExternalGovernanceProfile) -> str:
    subject_ids = profile.subjects.subject_ids
    owner_surfaces = profile.subjects.owner_surfaces
    for index, current_id in enumerate(subject_ids):
        if current_id != subject_id:
            continue
        if index < len(owner_surfaces):
            return owner_surfaces[index]
    return _first_text(profile.project.root_refs)


def _first_text(values: Iterable[object]) -> str:
    for value in values:
        token = str(value or '').strip()
        if token:
            return token
    return ''
