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
from typing import Tuple

from di_effect_contracts.repo.governance.external.composition import ExternalGovernanceProfile
from di_effect_contracts.repo.governance.external.composition import (
    build_external_transition_profile,
)
from di_effect_governance.kernel.external.profiles import load_external_governance_profile
from di_effect_governance.kernel.runtime_plans import build_governance_pack_manifest
from di_effect_tooling.repo.transition_packs.catalog import TRANSITION_PACK_MENTAL_MODEL

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION = 'di-effect.transition-profile.explain.v1'
TRANSITION_PROFILE_EXPLAIN_SCOPE = 'static-analysis-only'
_EXTERNAL_GOVERNANCE_PROFILE_KIND = 'external-governance'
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
    return {
        'schema_version': TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION,
        'mental_model': TRANSITION_PACK_MENTAL_MODEL,
        'scope': TRANSITION_PROFILE_EXPLAIN_SCOPE,
        'profile_kind': _EXTERNAL_GOVERNANCE_PROFILE_KIND,
        'profile_path': str(profile_path),
        'status': diagnostics['status'],
        'selected': {
            'rail': transition_profile.rail,
            'pack_id': pack.pack_id,
            'mode': transition_profile.mode,
            'profile_id': transition_profile.profile_id,
            'subject_refs': list(transition_profile.subject_refs),
        },
        'profile': transition_profile.to_dict(),
        'pack': pack.to_dict(),
        'runtime_posture': {
            'supported_modes': list(_SUPPORTED_GATE_A_MODES),
            'unsupported_actions': list(_UNSUPPORTED_ACTIONS),
            'will_scan': False,
            'will_execute_proofs': False,
            'will_write_evidence': False,
            'will_write_chronicle': False,
            'will_publish_projection': False,
            'will_mutate': False,
        },
        'diagnostics': diagnostics,
    }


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
            selected.get('rail') or profile.get('rail') or 'governance',
            selected.get('mode') or profile.get('mode') or 'observe',
        ),
        'pack: {}'.format(selected.get('pack_id') or 'governance'),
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


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return value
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
