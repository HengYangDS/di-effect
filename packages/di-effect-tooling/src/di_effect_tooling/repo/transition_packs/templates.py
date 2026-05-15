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

from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionPackManifest
from di_effect_contracts.repo.transitions.runtime.context.profiles import build_transition_profile
from di_effect_tooling.repo.transition_packs.catalog import iter_transition_pack_entries

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_PROFILE_TEMPLATE_SCHEMA_VERSION = 'di-effect.transition-profile.template.v1'
_DEFAULT_ROOT_REFS = ('.',)
_DEFAULT_ALLOWED_INTERVENTIONS = ('observe',)

# ============================================================================
# Public API
# ============================================================================


def build_transition_profile_template(
    *,
    pack_id: str,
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
    pack = _pack_manifest(pack_id)
    profile = build_transition_profile(
        profile_id=profile_id or 'profile.{}'.format(pack.pack_id),
        rail=pack.rail,
        mode=mode or pack.default_mode,
        root_refs=root_refs or _DEFAULT_ROOT_REFS,
        subject_refs=subject_refs or _default_subject_refs(pack),
        proof_set_ids=proof_set_ids or pack.proof_set_ids,
        command_refs=command_refs or (),
        evidence_sink_refs=evidence_sink_refs or pack.evidence_sink_refs,
        allowed_interventions=allowed_interventions or _DEFAULT_ALLOWED_INTERVENTIONS,
        metadata={
            'pack.id': pack.pack_id,
            'template.schema_version': TRANSITION_PROFILE_TEMPLATE_SCHEMA_VERSION,
            'template.source': 'di-effect repo transition profile-template',
        },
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
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _pack_manifest(pack_id: str) -> TransitionPackManifest:
    selected_pack_id = str(pack_id or '').strip().lower()
    if not selected_pack_id:
        raise ValueError('pack id is required')
    entries = iter_transition_pack_entries(pack_id=selected_pack_id)
    if len(entries) != 1:
        message = 'unknown transition pack: {}'.format(selected_pack_id)
        raise ValueError(message)
    return entries[0].manifest


def _default_subject_refs(pack: TransitionPackManifest) -> Tuple[str, ...]:
    subject_kind = pack.subject_kinds[0] if pack.subject_kinds else 'subject'
    return ('{}.example'.format(subject_kind),)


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
