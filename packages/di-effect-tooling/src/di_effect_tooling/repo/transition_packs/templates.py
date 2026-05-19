"""Transition profile template rendering.

Responsibility: render shared TransitionProfile JSON templates from current pack manifests.
Usage: import from transition profile template CLI and tests.
Boundary: static rendering only; no filesystem writes, scanning, proof execution, provider
execution, Chronicle writing, projection publishing, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Tuple
from typing import cast

from di_effect_contracts.repo.transitions.runtime.context.capability_packs import (
    build_capability_pack_contract,
)
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionPackManifest
from di_effect_contracts.repo.transitions.runtime.context.profiles import build_transition_profile
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.transition_packs.profile_flow.selection import selected_pack_or_raise
from di_effect_tooling.repo.transition_packs.scenarios import transition_profile_scenario_defaults

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_PROFILE_TEMPLATE_SCHEMA_VERSION = 'di-effect.transition-profile.template.v1'
_DEFAULT_ROOT_REFS = ('.',)
_DEFAULT_ALLOWED_INTERVENTIONS = ('observe',)

# ============================================================================
# Public API
# ============================================================================


def build_transition_profile_template(  # noqa: PLR0913
    *,
    pack_id: str = '',
    rail: str = '',
    scenario: str = '',
    profile_id: str = '',
    mode: str = '',
    root_refs: object = None,
    subject_refs: object = None,
    proof_set_ids: object = None,
    command_refs: object = None,
    evidence_sink_refs: object = None,
    allowed_interventions: object = None,
) -> Mapping[str, object]:
    """Return one shared TransitionProfile JSON template for a current pack."""
    scenario_defaults = transition_profile_scenario_defaults(scenario)
    selected_pack_id = pack_id or _text(scenario_defaults.get('pack_id'))
    selected_rail = rail or _text(scenario_defaults.get('rail'))
    pack = selected_pack_or_raise(rail=selected_rail, pack_id=selected_pack_id)
    metadata = {
        'pack.id': pack.pack_id,
        'scenario.id': scenario_defaults.get('scenario_id') or 'generic',
        'scenario.summary': scenario_defaults.get('scenario_summary') or '',
        'scenario.current_support': scenario_defaults.get('current_support') or '',
        'scenario.runtime_closure': scenario_defaults.get('runtime_closure') or '',
        'scenario.target_domain': scenario_defaults.get('target_domain') or '',
        'scenario.capability_domain': scenario_defaults.get('capability_domain') or '',
        'scenario.data_temporality': scenario_defaults.get('data_temporality') or '',
        'scenario.adapter_gate': scenario_defaults.get('adapter_gate') or '',
        'scenario.agentic_context_surface': scenario_defaults.get('agentic_context_surface') or '',
        'scenario.current_lts_execution': scenario_defaults.get('current_lts_execution') or '',
        'scenario.target_engine_execution': (
            scenario_defaults.get('target_engine_execution') or ''
        ),
        'scenario.provider_boundary': scenario_defaults.get('provider_boundary') or '',
        'template.schema_version': TRANSITION_PROFILE_TEMPLATE_SCHEMA_VERSION,
        'template.source': build_command_plane_tool_text('repo.transition.profile-template'),
    }
    metadata.update(_capability_contract_metadata(pack))
    profile = build_transition_profile(
        profile_id=profile_id
        or _text(scenario_defaults.get('profile_id'))
        or f'profile.{pack.pack_id}',
        rail=pack.rail,
        pack_id=pack.pack_id,
        mode=mode or pack.default_mode,
        root_refs=root_refs or scenario_defaults.get('root_refs') or _DEFAULT_ROOT_REFS,
        subject_refs=subject_refs
        or scenario_defaults.get('subject_refs')
        or _default_subject_refs(pack),
        proof_set_ids=proof_set_ids or scenario_defaults.get('proof_set_ids') or pack.proof_set_ids,
        command_refs=command_refs or scenario_defaults.get('command_refs') or (),
        evidence_sink_refs=evidence_sink_refs
        or scenario_defaults.get('evidence_sink_refs')
        or pack.evidence_sink_refs,
        allowed_interventions=allowed_interventions
        or scenario_defaults.get('allowed_interventions')
        or _DEFAULT_ALLOWED_INTERVENTIONS,
        metadata=metadata,
    )
    return profile.to_dict()


def transition_profile_template_summary_lines(
    profile: Mapping[str, object],
) -> Tuple[str, ...]:
    """Return compact human-readable summary lines for one profile template."""
    metadata = _mapping(profile.get('metadata'))
    return (
        'schema: {}'.format(
            metadata.get('template.schema_version') or TRANSITION_PROFILE_TEMPLATE_SCHEMA_VERSION
        ),
        'scenario: {}'.format(metadata.get('scenario.id') or 'generic'),
        'profile: {} rail={} mode={}'.format(
            profile.get('profile_id') or 'profile.default',
            profile.get('rail') or '-',
            profile.get('mode') or 'observe',
        ),
        'pack: {}'.format(metadata.get('pack.id') or '-'),
        'roots: {}'.format(_summary_tokens(profile.get('root_refs'))),
        'subjects: {}'.format(_summary_tokens(profile.get('subject_refs'))),
        'proofs: {}'.format(_summary_tokens(profile.get('proof_set_ids'))),
        'commands: {}'.format(_summary_tokens(profile.get('command_refs'))),
        'evidence: {}'.format(_summary_tokens(profile.get('evidence_sink_refs'))),
        'contract: {}'.format(metadata.get('capability.contract_id') or '-'),
        'agentic_context: {}'.format(metadata.get('scenario.agentic_context_surface') or '-'),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _default_subject_refs(pack: TransitionPackManifest) -> Tuple[str, ...]:
    subject_kind = pack.subject_kinds[0] if pack.subject_kinds else 'subject'
    return (f'{subject_kind}.example',)


def _capability_contract_metadata(pack: TransitionPackManifest) -> Mapping[str, object]:
    if pack.rail != 'capability':
        return {}
    contract = build_capability_pack_contract(
        pack,
        metadata={'source': 'transition-profile-template'},
    ).to_dict()
    authoring = _mapping(contract.get('authoring_contract'))
    return {
        'capability.contract_id': contract.get('contract_id') or '',
        'capability.runtime_plan_boundary': contract.get('runtime_plan_boundary') or '',
        'capability.authoring_stages': list(
            _tokens(_mapping(contract.get('authoring_flow')).get('stages'))
        ),
        'capability.runtime_plan_lowering_refs': list(
            _tokens(_mapping(contract.get('authoring_flow')).get('runtime_plan_lowering_refs'))
        ),
        'capability.required_profile_fields': list(
            _tokens(authoring.get('required_profile_fields'))
        ),
        'capability.optional_profile_fields': list(
            _tokens(authoring.get('optional_profile_fields'))
        ),
        'capability.proof_set_ids': list(_tokens(contract.get('proof_set_ids'))),
        'capability.evidence_sink_refs': list(_tokens(contract.get('evidence_sink_refs'))),
        'capability.current_lts_closure': contract.get('current_lts_closure') or '',
        'capability.downstream_boundaries': list(_tokens(contract.get('downstream_boundaries'))),
    }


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
