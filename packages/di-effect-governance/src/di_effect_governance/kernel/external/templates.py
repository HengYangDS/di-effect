"""External governance profile templates.

Responsibility: render starter external governance profile payloads for non-di-effect projects.
Usage: import from external governance template CLI and focused tests.
Boundary: static JSON projection only; no profile loading, filesystem writes, proof execution, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import cast

# ============================================================================
# Types and Constants
# ============================================================================

EXTERNAL_GOVERNANCE_TEMPLATE_SCHEMA_VERSION = 'di-effect.external-governance.template.v1'
EXTERNAL_GOVERNANCE_AGENTIC_CONTEXT_SCHEMA_VERSION = (
    'di-effect.external-governance.agentic-context.v1'
)
_DEFAULT_PROFILE_ID = 'external-project'
_DEFAULT_REPO_KIND = 'python'
_DEFAULT_ROOT_REFS = ('.',)
_DEFAULT_SUBJECT_IDS = ('project.external',)
_DEFAULT_OWNER_SURFACES = ('src',)
_DEFAULT_ALLOWED_INTERVENTIONS = ('observe', 'advise')
_DEFAULT_PROOF_SET_IDS = ('external-runtime-smoke',)
_DEFAULT_PROOF_COMMANDS = ('pytest',)
_DEFAULT_EVIDENCE_SINK_REFS = ('var/evidence/external-governance',)
_DEFAULT_AGENTIC_PROFILE_REF = 'governance-profile.json'

# ============================================================================
# Public API
# ============================================================================


def build_external_governance_profile_template(
    *,
    profile_id: str = '',
    repo_kind: str = '',
    root_refs: object = None,
    subject_ids: object = None,
    owner_surfaces: object = None,
    proof_set_ids: object = None,
    commands: object = None,
    evidence_sink_refs: object = None,
    mode: str = 'observe',
    allowed_interventions: object = None,
) -> Mapping[str, object]:
    """Return one starter external governance profile payload."""
    selected_profile_id = _text(profile_id) or _DEFAULT_PROFILE_ID
    selected_repo_kind = _text(repo_kind) or _DEFAULT_REPO_KIND
    return {
        'project': {
            'profile_id': selected_profile_id,
            'repo_kind': selected_repo_kind,
            'root_refs': list(_tokens(root_refs) or _DEFAULT_ROOT_REFS),
            'command_surfaces': list(_tokens(commands) or _DEFAULT_PROOF_COMMANDS),
            'language_constraints': _language_constraints(selected_repo_kind),
            'metadata': {
                'template.schema_version': EXTERNAL_GOVERNANCE_TEMPLATE_SCHEMA_VERSION,
                'template.source': 'di-effect repo governance external-template',
            },
        },
        'subjects': {
            'subject_ids': list(_tokens(subject_ids) or _DEFAULT_SUBJECT_IDS),
            'owner_surfaces': list(_tokens(owner_surfaces) or _DEFAULT_OWNER_SURFACES),
        },
        'policy': {
            'mode': _text(mode) or 'observe',
            'allowed_interventions': list(
                _tokens(allowed_interventions) or _DEFAULT_ALLOWED_INTERVENTIONS
            ),
        },
        'proof': {
            'proof_set_ids': list(_tokens(proof_set_ids) or _DEFAULT_PROOF_SET_IDS),
            'commands': list(_tokens(commands) or _DEFAULT_PROOF_COMMANDS),
            'changed_scope_strategy': 'profile-roots',
        },
        'evidence_sink': {
            'sink_id': 'local-json',
            'kind': 'local',
            'refs': list(_tokens(evidence_sink_refs) or _DEFAULT_EVIDENCE_SINK_REFS),
        },
        'agentic_context': _agentic_context_payload(
            profile_ref=_DEFAULT_AGENTIC_PROFILE_REF,
            subject_ids=_tokens(subject_ids) or _DEFAULT_SUBJECT_IDS,
            proof_commands=_tokens(commands) or _DEFAULT_PROOF_COMMANDS,
        ),
        'metadata': {
            'template.schema_version': EXTERNAL_GOVERNANCE_TEMPLATE_SCHEMA_VERSION,
            'template.current_support': (
                'observe/advise planning and explicit local filesystem proof/evidence closure'
            ),
            'template.unsupported_actions': [
                'provider_execution',
                'provider_persistence',
                'mutation',
                'rollback',
                'block',
                'auto',
            ],
        },
    }


def external_governance_template_summary_lines(
    payload: Mapping[str, object],
) -> tuple[str, ...]:
    """Return compact human-readable external template lines."""
    project = _mapping(payload.get('project'))
    subjects = _mapping(payload.get('subjects'))
    policy = _mapping(payload.get('policy'))
    proof = _mapping(payload.get('proof'))
    evidence = _mapping(payload.get('evidence_sink'))
    agentic_context = _mapping(payload.get('agentic_context'))
    metadata = _mapping(payload.get('metadata'))
    return (
        'schema: {}'.format(
            metadata.get('template.schema_version') or EXTERNAL_GOVERNANCE_TEMPLATE_SCHEMA_VERSION
        ),
        'profile: {} repo_kind={} mode={}'.format(
            project.get('profile_id') or _DEFAULT_PROFILE_ID,
            project.get('repo_kind') or _DEFAULT_REPO_KIND,
            policy.get('mode') or 'observe',
        ),
        'roots: {}'.format(_summary_tokens(project.get('root_refs'))),
        'subjects: {}'.format(_summary_tokens(subjects.get('subject_ids'))),
        'owners: {}'.format(_summary_tokens(subjects.get('owner_surfaces'))),
        'proofs: {}'.format(_summary_tokens(proof.get('proof_set_ids'))),
        'commands: {}'.format(_summary_tokens(proof.get('commands'))),
        'evidence: {}'.format(_summary_tokens(evidence.get('refs'))),
        'agentic_context: {}'.format(agentic_context.get('surface') or '-'),
        'unsupported: {}'.format(_summary_tokens(metadata.get('template.unsupported_actions'))),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _language_constraints(repo_kind: str) -> list:
    if repo_kind == 'python':
        return ['python']
    if repo_kind:
        return [repo_kind]
    return []


def _agentic_context_payload(
    *,
    profile_ref: str,
    subject_ids: object,
    proof_commands: object,
) -> Mapping[str, object]:
    return {
        'schema_version': EXTERNAL_GOVERNANCE_AGENTIC_CONTEXT_SCHEMA_VERSION,
        'rail': 'governance',
        'surface': 'transition-workcell-capsule',
        'profile_ref': profile_ref,
        'recommended_command': (
            'di-effect repo transition workcell --kind external-governance '
            f'--profile {profile_ref} --effect-level apply --filesystem-runtime --capsule'
        ),
        'handoff_fields': [
            'project.profile_id',
            'project.root_refs',
            'subjects.subject_ids',
            'proof.commands',
            'evidence_sink.refs',
        ],
        'subject_refs': list(_tokens(subject_ids)),
        'proof_commands': list(_tokens(proof_commands)),
        'provider_boundary': 'local proof/evidence closure only; no provider mutation',
        'mutation_policy': 'observe-advise-only',
    }


def _summary_tokens(value: object) -> str:
    tokens = _tokens(value)
    if not tokens:
        return '-'
    return ','.join(tokens)


def _tokens(value: object) -> tuple[str, ...]:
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


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}
