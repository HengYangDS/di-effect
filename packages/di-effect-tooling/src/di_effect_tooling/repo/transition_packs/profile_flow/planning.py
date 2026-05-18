"""Transition profile planning.

Responsibility: build provider-neutral transition plans from static profile explanations.
Usage: import from transition plan CLI, controlled run CLI, and focused tests.
Boundary: planning and JSON projection only; no proof execution, provider execution, persistence,
Chronicle writing, projection publishing, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_contracts.repo.transitions.contract.build import build_transition_contract
from di_effect_contracts.repo.transitions.runtime.artifacts import TransitionArtifact
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionPackManifest
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionProfile
from di_effect_contracts.repo.transitions.runtime.context.profiles import (
    coerce_transition_pack_manifest,
)
from di_effect_contracts.repo.transitions.runtime.context.profiles import coerce_transition_profile
from di_effect_contracts.repo.transitions.runtime.context.providers import (
    build_transition_provider_membrane,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_mode,
)
from di_effect_contracts.repo.transitions.runtime.plans import TransitionPlan
from di_effect_contracts.repo.transitions.runtime.plans import build_transition_plan
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.transition_packs.catalog import TRANSITION_PACK_MENTAL_MODEL
from di_effect_tooling.repo.transition_packs.explain import TRANSITION_PROFILE_KIND_AUTO
from di_effect_tooling.repo.transition_packs.explain import explain_profile_path

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_PLAN_SCHEMA_VERSION = 'di-effect.transition-plan.v1'
TRANSITION_PLAN_SCOPE = 'provider-neutral-planning-only'
_DEFAULT_STAGE_BY_PACK = {
    'governance': 'govern',
    'data-pipeline': 'compile',
    'orchestration-compiled-source': 'compile',
    'orchestration-projection': 'project',
}
_UNSUPPORTED_ACTIONS = (
    'mutation',
    'block',
    'auto',
    'rollback',
    'provider_execution',
    'provider_persistence',
)

# ============================================================================
# Public API
# ============================================================================


def build_transition_plan_result(
    path: Path,
    *,
    kind: str = TRANSITION_PROFILE_KIND_AUTO,
    pack_id: str = '',
    mode: str = '',
) -> Tuple[Mapping[str, object], Optional[TransitionPlan]]:
    """Return one transition plan payload and optional concrete plan object."""
    explanation = explain_profile_path(path, kind=kind, pack_id=pack_id)
    profile = coerce_transition_profile(_mapping(explanation.get('profile')))
    pack_payload = _mapping(explanation.get('pack'))
    pack = coerce_transition_pack_manifest(pack_payload) if pack_payload else None
    diagnostics = _mapping(explanation.get('diagnostics'))
    if explanation.get('status') != 'ready' or pack is None:
        return (
            _planning_payload(
                profile_path=path,
                explanation=explanation,
                profile=profile,
                pack=pack,
                plan=None,
                diagnostics=diagnostics,
            ),
            None,
        )
    selected_mode = normalize_transition_runtime_mode(mode or profile.mode)
    plan = _build_plan(profile, pack, mode=selected_mode)
    return (
        _planning_payload(
            profile_path=path,
            explanation=explanation,
            profile=profile,
            pack=pack,
            plan=plan,
            diagnostics=diagnostics,
        ),
        plan,
    )


def transition_plan_summary_lines(payload: Mapping[str, object]) -> Tuple[str, ...]:
    """Return compact human-readable transition plan lines."""
    selected = _mapping(payload.get('selected'))
    plan = _mapping(payload.get('plan'))
    diagnostics = _mapping(payload.get('diagnostics'))
    lines = [
        'schema: {}'.format(payload.get('schema_version') or TRANSITION_PLAN_SCHEMA_VERSION),
        'model: {}'.format(payload.get('mental_model') or TRANSITION_PACK_MENTAL_MODEL),
        'scope: {}'.format(payload.get('scope') or TRANSITION_PLAN_SCOPE),
        'status: {}'.format(payload.get('status') or 'unknown'),
        'profile: {} rail={} pack={} mode={}'.format(
            selected.get('profile_id') or 'profile.default',
            selected.get('rail') or '-',
            selected.get('pack_id') or '-',
            selected.get('mode') or 'observe',
        ),
        'plan: {}'.format(plan.get('plan_id') or '-'),
        'subjects: {}'.format(_summary_tokens(selected.get('subject_refs'))),
        'proofs: {}'.format(_summary_tokens(plan.get('proof_set_ids'))),
        'evidence: {}'.format(_summary_tokens(selected.get('evidence_sink_refs'))),
    ]
    warnings = _tokens(diagnostics.get('warnings'))
    if warnings:
        lines.append('warnings: {}'.format('; '.join(warnings)))
    return tuple(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_plan(
    profile: TransitionProfile,
    pack: TransitionPackManifest,
    *,
    mode: str,
) -> TransitionPlan:
    proof_set_ids = _merge_tokens(profile.proof_set_ids, pack.proof_set_ids)
    transition_contract = build_transition_contract(
        stage=_stage_for_pack(pack),
        subject_ids=profile.subject_refs,
        contract_ids=pack.contract_ids,
        owner_surfaces=pack.owner_surfaces,
        proof_set_ids=proof_set_ids,
        reuse_decision='reuse',
        reuse_decision_source='transition-profile',
        verbs=['plan', 'verify'],
        inscription_refs=profile.root_refs,
    )
    return build_transition_plan(
        transition_contract=transition_contract,
        mode=mode,
        profile_id=profile.profile_id,
        pack_id=pack.pack_id,
        proof_set_ids=proof_set_ids,
        metadata={
            'profile.rail': profile.rail,
            'profile.pack_id': profile.pack_id,
            'profile.root_refs': profile.root_refs,
            'profile.command_refs': profile.command_refs,
            'profile.evidence_sink_refs': profile.evidence_sink_refs,
            'profile.allowed_interventions': profile.allowed_interventions,
            'pack.rail': pack.rail,
            'pack.supported_modes': pack.supported_modes,
            'pack.unsupported_actions': pack.unsupported_actions,
            'pack.effect_levels': pack.effect_levels,
        },
    )


def _planning_payload(
    *,
    profile_path: Path,
    explanation: Mapping[str, object],
    profile: TransitionProfile,
    pack: Optional[TransitionPackManifest],
    plan: Optional[TransitionPlan],
    diagnostics: Mapping[str, object],
) -> Mapping[str, object]:
    selected = _mapping(explanation.get('selected'))
    status = 'ready' if plan is not None and explanation.get('status') == 'ready' else 'warning'
    return {
        'schema_version': TRANSITION_PLAN_SCHEMA_VERSION,
        'mental_model': TRANSITION_PACK_MENTAL_MODEL,
        'scope': TRANSITION_PLAN_SCOPE,
        'profile_path': str(profile_path),
        'status': status,
        'selected': {
            'profile_id': profile.profile_id,
            'rail': profile.rail,
            'pack_id': pack.pack_id if pack is not None else selected.get('pack_id') or '',
            'mode': plan.mode if plan is not None else profile.mode,
            'subject_refs': list(profile.subject_refs),
            'evidence_sink_refs': list(profile.evidence_sink_refs),
            'command_refs': list(profile.command_refs),
        },
        'profile': profile.to_dict(),
        'pack': pack.to_dict() if pack is not None else {},
        'provider_membrane': _provider_membrane_payload(pack),
        'plan': _plan_payload(plan) if plan is not None else {},
        'runtime_posture': {
            'supported_modes': list(pack.supported_modes) if pack is not None else [],
            'supported_effect_levels': list(pack.effect_levels) if pack is not None else [],
            'unsupported_actions': (
                list(pack.unsupported_actions) if pack is not None else list(_UNSUPPORTED_ACTIONS)
            ),
            'will_scan': False,
            'will_execute_proofs': False,
            'will_execute_provider': False,
            'will_write_evidence': False,
            'will_write_chronicle': False,
            'will_publish_projection': False,
            'will_mutate': False,
        },
        'diagnostics': diagnostics,
        'next_actions': _next_actions(profile_path=profile_path, plan=plan),
    }


def _plan_payload(plan: TransitionPlan) -> Mapping[str, object]:
    return {
        'plan_id': plan.plan_id,
        'mode': plan.mode,
        'status': plan.status,
        'profile_id': plan.profile_id,
        'pack_id': plan.pack_id,
        'transition_contract': plan.transition_contract.to_dict(),
        'artifacts': [_artifact_payload(artifact) for artifact in plan.artifacts],
        'proof_set_ids': list(plan.proof_set_ids),
        'metadata': plan.metadata.to_dict(),
    }


def _provider_membrane_payload(pack: Optional[TransitionPackManifest]) -> Mapping[str, object]:
    if pack is None:
        return {}
    return build_transition_provider_membrane(
        pack_id=pack.pack_id,
        rail=pack.rail,
        unsupported_actions=pack.unsupported_actions,
        boundary_refs=pack.entrypoint_refs,
        metadata={'source': 'transition-planning'},
    ).to_dict()


def _stage_for_pack(pack: TransitionPackManifest) -> str:
    return _DEFAULT_STAGE_BY_PACK.get(pack.pack_id, 'plan')


def _artifact_payload(artifact: TransitionArtifact) -> Mapping[str, object]:
    return {
        'artifact_id': artifact.artifact_id,
        'kind': artifact.kind,
        'subject_refs': list(artifact.subject_refs),
        'source_refs': list(artifact.source_refs),
        'source_digest': artifact.source_digest,
        'normalized_hash': artifact.normalized_hash,
        'compiler_id': artifact.compiler_id,
        'compiler_version': artifact.compiler_version,
        'projection_refs': list(artifact.projection_refs),
        'evidence_refs': list(artifact.evidence_refs),
        'metadata': artifact.metadata.to_dict(),
    }


def _next_actions(*, profile_path: Path, plan: Optional[TransitionPlan]) -> Tuple[str, ...]:
    if plan is None:
        return ('resolve diagnostics before running transition plan',)
    run_args = ('--profile', str(profile_path), '--mode', str(plan.mode))
    run_command = build_command_plane_tool_text('repo.transition.run', *run_args)
    actions = [run_command]
    metadata = plan.metadata.to_dict()
    if 'apply' in _tokens(metadata.get('pack.effect_levels')) and _tokens(
        metadata.get('profile.command_refs')
    ):
        actions.append(
            build_command_plane_tool_text(
                'repo.transition.run',
                *run_args,
                '--effect-level',
                'apply',
                '--filesystem-runtime',
            )
        )
    return tuple(actions)


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _merge_tokens(*rows: object) -> Tuple[str, ...]:
    values = []
    seen = set()
    for row in rows:
        for token in _tokens(row):
            if token in seen:
                continue
            seen.add(token)
            values.append(token)
    return tuple(values)


def _summary_tokens(value: object) -> str:
    tokens = _tokens(value)
    if not tokens:
        return '-'
    return ','.join(tokens)


def _tokens(value: object) -> Tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip() for item in value if str(item).strip())
    token = str(value).strip()
    if not token:
        return ()
    return (token,)
