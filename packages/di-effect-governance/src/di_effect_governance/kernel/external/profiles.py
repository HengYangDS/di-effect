"""External governance profile loading helpers.

Responsibility: load external governance JSON profiles into canonical profile contracts.
Usage: import from external governance CLI, transition profile explanation, and tests.
Boundary: profile loading and root resolution only; no scanning, proof execution, evidence IO,
Chronicle writing, projection publishing, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_contracts.repo.governance.external.composition import ExternalGovernanceProfile
from di_effect_contracts.repo.governance.external.composition import (
    build_external_governance_profile,
)
from di_effect_contracts.repo.governance.external.evidence import build_evidence_sink
from di_effect_contracts.repo.governance.external.policy import build_policy_profile
from di_effect_contracts.repo.governance.external.project import build_project_profile
from di_effect_contracts.repo.governance.external.proof import build_proof_profile
from di_effect_contracts.repo.governance.external.subjects import build_subject_map
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping

# ============================================================================
# Public API
# ============================================================================


def load_external_governance_profile(path: Path) -> ExternalGovernanceProfile:
    """Load one external governance profile JSON file."""
    payload = load_json_mapping(path, encoding='utf-8')
    return external_governance_profile_from_mapping(payload, base_dir=path.parent)


def external_governance_profile_from_mapping(
    payload: Mapping[str, object],
    *,
    base_dir: Path,
) -> ExternalGovernanceProfile:
    """Build an external governance profile from one JSON-like mapping."""
    project = _mapping(payload.get('project'))
    subjects = _mapping(payload.get('subjects'))
    policy = _mapping(payload.get('policy'))
    proof = _mapping(payload.get('proof'))
    evidence_sink = _mapping(payload.get('evidence_sink'))
    return build_external_governance_profile(
        project=build_project_profile(
            profile_id=str(project.get('profile_id') or ''),
            repo_kind=str(project.get('repo_kind') or ''),
            root_refs=_resolve_root_refs(project.get('root_refs'), base_dir),
            command_surfaces=project.get('command_surfaces'),
            language_constraints=project.get('language_constraints'),
            metadata=_mapping(project.get('metadata')),
        ),
        subjects=build_subject_map(
            subject_ids=subjects.get('subject_ids'),
            owner_surfaces=subjects.get('owner_surfaces'),
            owner_refs=subjects.get('owner_refs'),
            metadata=_mapping(subjects.get('metadata')),
        ),
        policy=build_policy_profile(
            mode=str(policy.get('mode') or 'observe'),
            allowed_interventions=policy.get('allowed_interventions'),
            metadata=_mapping(policy.get('metadata')),
        ),
        proof=build_proof_profile(
            proof_set_ids=proof.get('proof_set_ids'),
            commands=proof.get('commands'),
            changed_scope_strategy=str(proof.get('changed_scope_strategy') or ''),
            metadata=_mapping(proof.get('metadata')),
        ),
        evidence_sink=build_evidence_sink(
            sink_id=str(evidence_sink.get('sink_id') or ''),
            kind=str(evidence_sink.get('kind') or 'local'),
            refs=evidence_sink.get('refs'),
            metadata=_mapping(evidence_sink.get('metadata')),
        ),
        metadata=_mapping(payload.get('metadata')),
    )


def resolve_external_profile_runtime_root(
    profile: ExternalGovernanceProfile,
    profile_path: Path,
) -> Path:
    """Return the local runtime root for one external profile."""
    root_ref = first_profile_text(profile.project.root_refs)
    if root_ref:
        return Path(root_ref)
    return profile_path.parent


def first_profile_text(values: object) -> str:
    """Return the first non-empty text token from one profile field."""
    for value in _sequence(values):
        token = str(value or '').strip()
        if token:
            return token
    return ''


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_root_refs(value: object, base_dir: Path) -> object:
    refs = []
    for ref in _sequence(value):
        path = Path(str(ref))
        if path.is_absolute():
            refs.append(str(path))
        else:
            refs.append(str(base_dir / path))
    return refs


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return value
    return (value,)
