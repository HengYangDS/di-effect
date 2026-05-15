"""External project governance CLI surface.

Responsibility: expose the observe/advise external governance runtime as a command-plane callable.
Usage: invoke through ``di-effect repo governance external-run --profile profile.json``.
Boundary: CLI parsing and runtime composition only; filesystem adapters run only when explicitly
requested.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_contracts.repo.governance.external.composition import (
    build_external_governance_profile,
)
from di_effect_contracts.repo.governance.external.evidence import build_evidence_sink
from di_effect_contracts.repo.governance.external.policy import build_policy_profile
from di_effect_contracts.repo.governance.external.project import build_project_profile
from di_effect_contracts.repo.governance.external.proof import build_proof_profile
from di_effect_contracts.repo.governance.external.subjects import build_subject_map
from di_effect_governance.kernel.adapters.filesystem.chronicle import FilesystemChroniclePublisher
from di_effect_governance.kernel.adapters.filesystem.evidence import FilesystemEvidencePublisher
from di_effect_governance.kernel.adapters.filesystem.projection import FilesystemProjectionPublisher
from di_effect_governance.kernel.adapters.filesystem.proof import CommandProofRunner
from di_effect_governance.kernel.adapters.filesystem.state import FilesystemStateScanner
from di_effect_governance.kernel.adapters.runtime import GovernanceRuntimeAdapters
from di_effect_governance.kernel.external.runtime import run_external_governance_profile

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = 'di-effect repo governance external-run'
_DEFAULT_EVIDENCE_SINK = 'var/evidence'

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the external project governance command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    profile_path = Path(namespace.profile)
    try:
        profile = _load_external_profile(profile_path)
        adapters = (
            _filesystem_adapters(profile, profile_path) if namespace.filesystem_runtime else None
        )
        result = run_external_governance_profile(
            profile,
            mode=namespace.mode,
            subject_ids=namespace.subject or None,
            contract_ids=namespace.contract or None,
            runtime_adapters=adapters,
        )
    except (OSError, TypeError, ValueError) as exc:
        _emit_error('external governance profile invalid', exc)
        return 2
    if result.is_failure():
        _emit_governance_error(result.error)
        return 1
    sys.stdout.write(json.dumps(_outcome_payload(result.unwrap()), indent=2, sort_keys=True))
    sys.stdout.write('\n')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Run external project governance observe/advise runtime.',
    )
    parser.add_argument('--profile', required=True, help='Path to an external governance profile.')
    parser.add_argument(
        '--mode',
        default='observe',
        choices=('observe', 'advise'),
        help='Runtime mode.',
    )
    parser.add_argument(
        '--subject',
        action='append',
        default=[],
        help='Subject id to include; may be repeated.',
    )
    parser.add_argument(
        '--contract',
        action='append',
        default=[],
        help='Contract id to attach to resolved subjects; may be repeated.',
    )
    parser.add_argument(
        '--filesystem-runtime',
        action='store_true',
        help='Run explicit local filesystem adapters for refs and evidence.',
    )
    return parser


def _load_external_profile(path: Path) -> object:
    payload = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(payload, Mapping):
        raise TypeError('profile payload must be a JSON object')
    base_dir = path.parent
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


def _resolve_root_refs(value: object, base_dir: Path) -> object:
    refs = []
    for ref in _sequence(value):
        path = Path(str(ref))
        if path.is_absolute():
            refs.append(str(path))
        else:
            refs.append(str(base_dir / path))
    return refs


def _filesystem_adapters(profile: object, profile_path: Path) -> GovernanceRuntimeAdapters:
    root = _runtime_root(profile, profile_path)
    sink_ref = _first_text(profile.evidence_sink.refs) or _DEFAULT_EVIDENCE_SINK
    return GovernanceRuntimeAdapters(
        state_scanner=FilesystemStateScanner(root),
        proof_runner=CommandProofRunner(root, sink_ref=_join_sink(sink_ref, 'proofs')),
        evidence_publisher=FilesystemEvidencePublisher(
            root, sink_ref=_join_sink(sink_ref, 'bundles')
        ),
        chronicle_publisher=FilesystemChroniclePublisher(
            root, sink_ref=_join_sink(sink_ref, 'chronicle')
        ),
        projection_publisher=FilesystemProjectionPublisher(
            root, sink_ref=_join_sink(sink_ref, 'projections')
        ),
    )


def _runtime_root(profile: object, profile_path: Path) -> Path:
    root_ref = _first_text(profile.project.root_refs)
    if root_ref:
        return Path(root_ref)
    return profile_path.parent


def _outcome_payload(outcome: object) -> Mapping[str, object]:
    evidence = outcome.evidence_bundle
    return {
        'status': outcome.status,
        'notes': outcome.notes,
        'run_id': outcome.run.run_id,
        'plan_id': outcome.run.plan.plan_id,
        'mode': outcome.run.plan.mode,
        'profile_id': outcome.run.plan.profile_id,
        'pack_id': outcome.run.plan.pack_id,
        'subject_ids': outcome.run.plan.transition_contract.to_dict().get('subject_ids', []),
        'proof_set_ids': list(evidence.proof_set_ids) if evidence is not None else [],
        'evidence_refs': list(evidence.evidence_refs) if evidence is not None else [],
        'backend_refs': list(outcome.run.backend_refs),
        'chronicle_event': outcome.chronicle_event.to_dict(),
        'metadata': outcome.metadata.to_dict(),
    }


def _emit_error(reason: str, exc: BaseException) -> None:
    sys.stderr.write(
        json.dumps(
            {'status': 'failed', 'reason': reason, 'error': str(exc)},
            indent=2,
            sort_keys=True,
        )
    )
    sys.stderr.write('\n')


def _emit_governance_error(error: object) -> None:
    sys.stderr.write(
        json.dumps(
            {
                'status': 'failed',
                'code': error.code,
                'message': error.message,
                'stage': error.stage,
                'subject_ids': list(error.subject_ids),
                'details': error.details.to_dict(),
            },
            indent=2,
            sort_keys=True,
        )
    )
    sys.stderr.write('\n')


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return value
    return {}


def _sequence(value: object) -> Sequence[object]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return value
    return (value,)


def _first_text(values: object) -> str:
    for value in _sequence(values):
        token = str(value or '').strip()
        if token:
            return token
    return ''


def _join_sink(sink_ref: str, name: str) -> str:
    return str(Path(sink_ref) / name)
