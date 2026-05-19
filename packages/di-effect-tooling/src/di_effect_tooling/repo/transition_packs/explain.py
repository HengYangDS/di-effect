"""Transition profile explanation projection.

Responsibility: explain current Gate A transition profiles without executing runtime effects.
Usage: import from transition pack CLI and tests that need profile-to-pack diagnostics.
Boundary: static projection only; no scanning, proof execution, evidence writing, Chronicle
writing, provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_contracts.repo.governance.external.composition import ExternalGovernanceProfile
from di_effect_contracts.repo.governance.external.composition import (
    build_external_transition_profile,
)
from di_effect_contracts.repo.transitions.runtime.context.capability_packs import (
    build_capability_pack_contract,
)
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionPackManifest
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionProfile
from di_effect_contracts.repo.transitions.runtime.context.profiles import coerce_transition_profile
from di_effect_governance.kernel.external.profiles import external_governance_profile_from_mapping
from di_effect_governance.kernel.external.profiles import load_external_governance_profile
from di_effect_governance.kernel.runtime_plans import build_governance_pack_manifest
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.transition_packs.catalog import TRANSITION_PACK_MENTAL_MODEL
from di_effect_tooling.repo.transition_packs.profile_flow.selection import pack_selection_warnings
from di_effect_tooling.repo.transition_packs.profile_flow.selection import select_transition_pack

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION = 'di-effect.transition-profile.explain.v1'
TRANSITION_PROFILE_EXPLAIN_SCOPE = 'static-analysis-only'
TRANSITION_PROFILE_KIND_AUTO = 'auto'
_EXTERNAL_GOVERNANCE_PROFILE_KIND = 'external-governance'
_SHARED_TRANSITION_PROFILE_KIND = 'transition-profile'
_PROFILE_KINDS = (
    TRANSITION_PROFILE_KIND_AUTO,
    _EXTERNAL_GOVERNANCE_PROFILE_KIND,
    _SHARED_TRANSITION_PROFILE_KIND,
)
_SUPPORTED_GATE_A_MODES = ('observe', 'advise')
_SUPPORTED_GATE_A_INTERVENTIONS = ('observe', 'advise')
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


def explain_profile_path(
    path: Path,
    *,
    kind: str = TRANSITION_PROFILE_KIND_AUTO,
    pack_id: str = '',
) -> Mapping[str, object]:
    """Return a static Gate A explanation for one supported transition profile file."""
    payload = _load_profile_mapping(path)
    selected_kind = _resolve_profile_kind(payload, kind)
    if selected_kind == _EXTERNAL_GOVERNANCE_PROFILE_KIND:
        profile = external_governance_profile_from_mapping(payload, base_dir=path.parent)
        return explain_external_governance_profile(profile, profile_path=path)
    profile = coerce_transition_profile(payload)
    return explain_transition_profile(profile, profile_path=path, pack_id=pack_id)


def explain_external_governance_profile_path(path: Path) -> Mapping[str, object]:
    """Return a static Gate A explanation for one external governance profile path."""
    profile = load_external_governance_profile(path)
    return explain_external_governance_profile(profile, profile_path=path)


def explain_external_governance_profile(
    profile: ExternalGovernanceProfile,
    *,
    profile_path: Path,
) -> Mapping[str, object]:
    """Return a static Gate A explanation for one external governance profile."""
    transition_profile = build_external_transition_profile(profile)
    pack = build_governance_pack_manifest(
        proof_set_ids=profile.proof.proof_set_ids,
        metadata={'external.profile_id': profile.project.profile_id},
    )
    diagnostics = _diagnostics(profile)
    return _profile_explanation_payload(
        profile_kind=_EXTERNAL_GOVERNANCE_PROFILE_KIND,
        profile_path=profile_path,
        transition_profile=transition_profile,
        pack=pack,
        diagnostics=diagnostics,
    )


def explain_transition_profile(
    profile: TransitionProfile,
    *,
    profile_path: Path,
    pack_id: str = '',
) -> Mapping[str, object]:
    """Return a static Gate A explanation for one shared transition profile."""
    selection = select_transition_pack(profile=profile, pack_id=pack_id)
    diagnostics = _transition_profile_diagnostics(profile, selection=selection)
    selected_pack = selection.get('pack')
    pack = selected_pack if isinstance(selected_pack, TransitionPackManifest) else None
    return _profile_explanation_payload(
        profile_kind=_SHARED_TRANSITION_PROFILE_KIND,
        profile_path=profile_path,
        transition_profile=profile,
        pack=pack,
        diagnostics=diagnostics,
    )


def transition_profile_explain_summary_lines(
    payload: Mapping[str, object],
) -> Tuple[str, ...]:
    """Return compact human-readable profile explanation lines."""
    selected = _mapping(payload.get('selected'))
    diagnostics = _mapping(payload.get('diagnostics'))
    runtime_posture = _mapping(payload.get('runtime_posture'))
    profile = _mapping(payload.get('profile'))
    warnings = _tokens(diagnostics.get('warnings'))
    lines = [
        'schema: {}'.format(
            payload.get('schema_version') or TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION
        ),
        'model: {}'.format(payload.get('mental_model') or TRANSITION_PACK_MENTAL_MODEL),
        'scope: {}'.format(payload.get('scope') or TRANSITION_PROFILE_EXPLAIN_SCOPE),
        'status: {}'.format(payload.get('status') or diagnostics.get('status') or 'unknown'),
        'profile: {} rail={} mode={}'.format(
            selected.get('profile_id') or profile.get('profile_id') or 'profile.default',
            selected.get('rail') or profile.get('rail') or '-',
            selected.get('mode') or profile.get('mode') or 'observe',
        ),
        'pack: {}'.format(selected.get('pack_id') or '-'),
        'subjects: {}'.format(_summary_tokens(selected.get('subject_refs'))),
        'proofs: {}'.format(_summary_tokens(profile.get('proof_set_ids'))),
        'commands: {}'.format(_summary_tokens(profile.get('command_refs'))),
        'evidence: {}'.format(_summary_tokens(profile.get('evidence_sink_refs'))),
        'unsupported: {}'.format(_summary_tokens(runtime_posture.get('unsupported_actions'))),
    ]
    if warnings:
        lines.append('warnings: {}'.format('; '.join(warnings)))
    return tuple(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _profile_explanation_payload(
    *,
    profile_kind: str,
    profile_path: Path,
    transition_profile: TransitionProfile,
    pack: Optional[TransitionPackManifest],
    diagnostics: Mapping[str, object],
) -> Mapping[str, object]:
    pack_id = pack.pack_id if pack is not None else ''
    supported_modes = (
        pack.supported_modes
        if pack is not None and pack.supported_modes
        else (_SUPPORTED_GATE_A_MODES)
    )
    unsupported_actions = (
        pack.unsupported_actions
        if pack is not None and pack.unsupported_actions
        else (_UNSUPPORTED_ACTIONS)
    )
    effect_levels = pack.effect_levels if pack is not None and pack.effect_levels else ()
    capability_contract = _capability_contract_payload(pack)
    return {
        'schema_version': TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION,
        'mental_model': TRANSITION_PACK_MENTAL_MODEL,
        'scope': TRANSITION_PROFILE_EXPLAIN_SCOPE,
        'profile_kind': profile_kind,
        'profile_path': str(profile_path),
        'status': diagnostics['status'],
        'selected': {
            'rail': transition_profile.rail,
            'pack_id': pack_id,
            'mode': transition_profile.mode,
            'profile_id': transition_profile.profile_id,
            'subject_refs': list(transition_profile.subject_refs),
        },
        'profile': transition_profile.to_dict(),
        'pack': pack.to_dict() if pack is not None else {},
        'capability_contract': capability_contract,
        'runtime_posture': {
            'supported_modes': list(supported_modes),
            'supported_effect_levels': list(effect_levels),
            'unsupported_actions': list(unsupported_actions),
            'will_scan': False,
            'will_execute_proofs': False,
            'will_write_evidence': False,
            'will_write_chronicle': False,
            'will_publish_projection': False,
            'will_mutate': False,
        },
        'diagnostics': diagnostics,
        'next_actions': _next_actions(
            profile_path=profile_path,
            transition_profile=transition_profile,
            pack=pack,
            diagnostics=diagnostics,
        ),
    }


def _diagnostics(profile: ExternalGovernanceProfile) -> Mapping[str, object]:
    warnings = []
    if not profile.project.root_refs:
        warnings.append('profile has no root refs')
    if not profile.subjects.subject_ids:
        warnings.append('profile has no subject ids')
    if not profile.proof.proof_set_ids:
        warnings.append('profile has no proof set ids')
    if not profile.proof.commands:
        warnings.append('profile has no proof commands')
    unsupported_interventions = tuple(
        token
        for token in profile.policy.allowed_interventions
        if token not in _SUPPORTED_GATE_A_INTERVENTIONS
    )
    if unsupported_interventions:
        warnings.append(
            'unsupported interventions declared: {}'.format(','.join(unsupported_interventions))
        )
    return {
        'status': 'warning' if warnings else 'ready',
        'warnings': warnings,
        'unsupported_interventions': list(unsupported_interventions),
    }


def _transition_profile_diagnostics(
    profile: TransitionProfile,
    *,
    selection: Mapping[str, object],
) -> Mapping[str, object]:
    warnings = list(pack_selection_warnings(selection))
    pack = selection.get('pack')
    if isinstance(pack, TransitionPackManifest) and pack.rail == 'capability':
        warnings.extend(_capability_contract_warnings(profile, pack))
    else:
        if not profile.rail:
            warnings.append('profile has no rail')
        if not profile.root_refs:
            warnings.append('profile has no root refs')
        if not profile.subject_refs:
            warnings.append('profile has no subject refs')
        if not profile.proof_set_ids:
            warnings.append('profile has no proof set ids')
        if not profile.command_refs:
            warnings.append('profile has no command refs')
    unsupported_interventions = tuple(
        token
        for token in profile.allowed_interventions
        if token not in _SUPPORTED_GATE_A_INTERVENTIONS
    )
    if unsupported_interventions:
        warnings.append(
            'unsupported interventions declared: {}'.format(','.join(unsupported_interventions))
        )
    return {
        'status': 'warning' if warnings else 'ready',
        'warnings': warnings,
        'unsupported_interventions': list(unsupported_interventions),
        'pack_selection': _mapping(selection.get('pack_selection')),
        'capability_contract': _capability_contract_diagnostics(pack),
    }


def _capability_contract_warnings(
    profile: TransitionProfile,
    pack: TransitionPackManifest,
) -> Tuple[str, ...]:
    contract = _capability_contract_payload(pack)
    required_fields = _tokens(
        _mapping(contract.get('authoring_contract')).get('required_profile_fields')
    )
    warnings = []
    for field_name in required_fields:
        if _profile_field_present(profile, pack, field_name):
            continue
        warnings.append(f'profile missing required capability field: {field_name}')
    return tuple(warnings)


def _capability_contract_diagnostics(pack: object) -> Mapping[str, object]:
    contract = _capability_contract_payload(pack)
    if not contract:
        return {}
    authoring_flow = _mapping(contract.get('authoring_flow'))
    return {
        'contract_id': contract.get('contract_id') or '',
        'runtime_plan_boundary': contract.get('runtime_plan_boundary') or '',
        'runtime_plan_lowering_refs': list(
            _tokens(authoring_flow.get('runtime_plan_lowering_refs'))
        ),
        'authoring_stages': list(_tokens(authoring_flow.get('stages'))),
        'proof_set_ids': list(_tokens(contract.get('proof_set_ids'))),
        'evidence_sink_refs': list(_tokens(contract.get('evidence_sink_refs'))),
        'required_profile_fields': list(
            _tokens(_mapping(contract.get('authoring_contract')).get('required_profile_fields'))
        ),
    }


def _capability_contract_payload(pack: object) -> Mapping[str, object]:
    if not isinstance(pack, TransitionPackManifest) or pack.rail != 'capability':
        return {}
    return build_capability_pack_contract(
        pack,
        metadata={'source': 'transition-profile-explain'},
    ).to_dict()


def _profile_field_present(
    profile: TransitionProfile,
    pack: TransitionPackManifest,
    field_name: str,
) -> bool:
    if field_name == 'rail':
        return bool(profile.rail or pack.rail)
    if field_name == 'pack_id':
        return bool(profile.pack_id or pack.pack_id)
    value = getattr(profile, field_name, None)
    if isinstance(value, (list, tuple)):
        return bool(value)
    return bool(value)


def _next_actions(
    *,
    profile_path: Path,
    transition_profile: TransitionProfile,
    pack: Optional[TransitionPackManifest],
    diagnostics: Mapping[str, object],
) -> Tuple[str, ...]:
    warnings = _tokens(diagnostics.get('warnings'))
    if warnings:
        actions = ['resolve diagnostics before planning']
        pack_selection = _mapping(diagnostics.get('pack_selection'))
        if pack_selection.get('ambiguous'):
            matched = _summary_tokens(pack_selection.get('matched_pack_ids'))
            actions.append(f'choose one pack with --pack from {matched}')
        return tuple(actions)
    pack_id = pack.pack_id if pack is not None else transition_profile.pack_id
    plan_args = ['--profile', str(profile_path)]
    run_args = ['--profile', str(profile_path), '--mode', str(transition_profile.mode)]
    if pack_id and not transition_profile.pack_id:
        plan_args.extend(('--pack', pack_id))
        run_args.extend(('--pack', pack_id))
    plan_command = build_command_plane_tool_text('repo.transition.plan', *plan_args)
    run_command = build_command_plane_tool_text('repo.transition.run', *run_args)
    actions = [plan_command, run_command]
    effect_levels = pack.effect_levels if pack is not None else ()
    if 'apply' in _tokens(effect_levels) and transition_profile.command_refs:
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


def _load_profile_mapping(path: Path) -> Mapping[str, object]:
    return load_json_mapping(path, encoding='utf-8')


def _resolve_profile_kind(payload: Mapping[str, object], kind: str) -> str:
    selected_kind = _text(kind).lower() or TRANSITION_PROFILE_KIND_AUTO
    if selected_kind not in _PROFILE_KINDS:
        message = f'unsupported transition profile kind: {selected_kind}'
        raise ValueError(message)
    if selected_kind != TRANSITION_PROFILE_KIND_AUTO:
        return selected_kind
    if _looks_like_external_governance_profile(payload):
        return _EXTERNAL_GOVERNANCE_PROFILE_KIND
    return _SHARED_TRANSITION_PROFILE_KIND


def _looks_like_external_governance_profile(payload: Mapping[str, object]) -> bool:
    return any(key in payload for key in ('project', 'subjects', 'policy', 'proof'))


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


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


def _text(value: object) -> str:
    return str(value or '').strip()
