"""Experiment-lane bounded mutation helpers.

Responsibility: bind experiment-lane semantics to existing task-worktree and closeout helpers.
Usage: import from experiment CLI surfaces after retained status and comparison reports exist.
Boundary: experiment validation and disposition artifact writing only; git/worktree mutation stays
inside canonical task-worktree, closeout, retirement, and archive helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from attrs import frozen

from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_output,
)
from di_effect_tooling.repo.task_branch.archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.task_branch.archive import archive_task_branch_refs
from di_effect_tooling.repo.task_branch.experiment.status import build_experiment_lane_status
from di_effect_tooling.repo.task_branch.experiment.status import normalize_experiment_slug
from di_effect_tooling.repo.task_closeout.closeout import TaskBranchCloseoutResult
from di_effect_tooling.repo.task_closeout.closeout import closeout_task_branch
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.bootstrap.control import ensure_task_worktree
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.retirement import TaskWorktreeRetirementResult
from di_effect_tooling.repo.task_worktree.retirement import retire_task_worktree

# ============================================================================
# Types and Constants
# ============================================================================

EXPERIMENT_CANDIDATE_DISPOSITION_SCHEMA_VERSION = 'di-effect.experiment-candidate-disposition.v1'
EXPERIMENT_OPERATION_SCHEMA_VERSION = 'di-effect.experiment-operation.v1'
ALLOWED_CANDIDATE_DISPOSITIONS = ('rejected', 'superseded', 'deferred')
_EXPERIMENT_EVIDENCE_PREFIXES = ('var/artifacts/', 'var/evidence/')


@frozen
class _ExperimentCandidateCreationResult:
    """Structured result for one experiment candidate worktree creation."""

    experiment_slug: str
    candidate: str
    branch_name: str
    bootstrap: TaskWorktreeBootstrapResult

    def to_dict(self) -> Mapping[str, object]:
        """Return a JSON-serializable result payload."""
        return {
            'schema_version': EXPERIMENT_OPERATION_SCHEMA_VERSION,
            'operation': 'create_candidate',
            'experiment_slug': self.experiment_slug,
            'candidate': self.candidate,
            'branch_name': self.branch_name,
            'worktree_path': self.bootstrap.worktree_path.as_posix(),
            'created': bool(self.bootstrap.created),
            'reused_existing': bool(self.bootstrap.reused_existing),
            'primary_branch': self.bootstrap.primary_status.expected_branch,
            'primary_root': self.bootstrap.primary_status.primary_worktree.path.as_posix(),
            'policy': _operation_policy(mutates_worktrees=True, mutates_branches=True),
        }


@frozen
class _ExperimentWinnerAbsorptionResult:
    """Structured result for one selected experiment candidate closeout."""

    experiment_slug: str
    winner_candidate: str
    branch_name: str
    evidence_refs: tuple[str, ...]
    closeout: TaskBranchCloseoutResult

    def to_dict(self) -> Mapping[str, object]:
        """Return a JSON-serializable result payload."""
        return {
            'schema_version': EXPERIMENT_OPERATION_SCHEMA_VERSION,
            'operation': 'absorb_winner',
            'experiment_slug': self.experiment_slug,
            'winner_candidate': self.winner_candidate,
            'branch_name': self.branch_name,
            'evidence_refs': self.evidence_refs,
            'integration_ran': self.closeout.integration_result is not None,
            'retirement_ran': self.closeout.retirement_result is not None,
            'archive_ran': self.closeout.archive_result is not None,
            'preserved_branch': self.closeout.preserved_branch,
            'preserved_worktree_path': (
                self.closeout.preserved_worktree_path.as_posix()
                if self.closeout.preserved_worktree_path is not None
                else ''
            ),
            'primary_branch': self.closeout.primary_status.expected_branch,
            'primary_root': self.closeout.primary_status.primary_worktree.path.as_posix(),
            'decision_summary': _decision_summary_dict(self.closeout),
            'policy': _operation_policy(mutates_worktrees=True, mutates_branches=True),
        }


@frozen
class _ExperimentCandidateDispositionResult:
    """Structured result for one non-winning experiment candidate disposition."""

    experiment_slug: str
    candidate: str
    branch_name: str
    disposition: str
    reason: str
    evidence_refs: tuple[str, ...]
    disposition_path: Path
    status_snapshot: Mapping[str, object]
    retirement: TaskWorktreeRetirementResult | None = None
    archive: TaskBranchRefArchiveBatchResult | None = None

    def to_dict(self) -> Mapping[str, object]:
        """Return a JSON-serializable result payload."""
        return {
            'schema_version': EXPERIMENT_OPERATION_SCHEMA_VERSION,
            'operation': 'dispose_candidate',
            'experiment_slug': self.experiment_slug,
            'candidate': self.candidate,
            'branch_name': self.branch_name,
            'disposition': self.disposition,
            'reason': self.reason,
            'evidence_refs': self.evidence_refs,
            'disposition_path': self.disposition_path.as_posix(),
            'status_snapshot': _candidate_snapshot(self.status_snapshot),
            'retirement_ran': self.retirement is not None,
            'archive_ran': self.archive is not None,
            'retired_worktree_path': (
                self.retirement.worktree_path.as_posix() if self.retirement is not None else ''
            ),
            'archive_root': _archive_root(self),
            'archived_ref_count': _archived_ref_count(self),
            'deleted_local_refs': _deleted_local_refs(self),
            'policy': _operation_policy(mutates_worktrees=True, mutates_branches=True),
        }


# ============================================================================
# Public API
# ============================================================================


def experiment_candidate_branch_name(experiment_slug: str, candidate: str) -> str:
    """Return the canonical local task branch for one experiment candidate."""
    slug = normalize_experiment_slug(experiment_slug)
    candidate_name = _normalize_candidate_name(candidate)
    return normalize_task_branch_name(f'task/{slug}/candidate/{candidate_name}')


def experiment_candidate_disposition_ref(experiment_slug: str, candidate: str) -> str:
    """Return the canonical disposition JSON path for one experiment candidate."""
    slug = normalize_experiment_slug(experiment_slug)
    candidate_name = _normalize_candidate_name(candidate)
    return f'var/artifacts/experiments/{slug}/dispositions/{candidate_name}.json'


def create_experiment_candidate(
    primary_root: Path,
    *,
    experiment_slug: str,
    candidate: str,
    current_root: Path | None = None,
    target_path: Path | None = None,
    base_ref: str | None = None,
    expected_primary_branch: str | None = None,
) -> _ExperimentCandidateCreationResult:
    """Create or reuse the canonical linked task worktree for one experiment candidate."""
    slug = _require_experiment_slug(experiment_slug)
    candidate_name = _normalize_candidate_name(candidate)
    branch_name = experiment_candidate_branch_name(slug, candidate_name)
    bootstrap = ensure_task_worktree(
        primary_root,
        branch_name=branch_name,
        current_root=current_root,
        target_path=target_path,
        base_ref=base_ref,
        expected_primary_branch=expected_primary_branch,
    )
    return _ExperimentCandidateCreationResult(
        experiment_slug=slug,
        candidate=candidate_name,
        branch_name=branch_name,
        bootstrap=bootstrap,
    )


def absorb_experiment_winner(
    primary_root: Path,
    *,
    experiment_slug: str,
    winner_candidate: str,
    current_root: Path | None = None,
    target_path: Path | None = None,
    archive_root: Path | None = None,
    expected_primary_branch: str | None = None,
    promote_release: bool = False,
    delete: bool = False,
) -> _ExperimentWinnerAbsorptionResult:
    """Absorb one selected experiment candidate through normal task closeout."""
    slug = _require_experiment_slug(experiment_slug)
    candidate_name = _normalize_candidate_name(winner_candidate)
    status = build_experiment_lane_status(
        primary_root,
        experiment_slug=slug,
        max_candidates=-1,
        max_evidence_refs_per_candidate=-1,
    )
    candidate_row = _require_candidate_row(status, candidate_name)
    branch_name = str(
        candidate_row.get('branch') or experiment_candidate_branch_name(slug, candidate_name)
    )
    evidence_refs = _candidate_evidence_refs(candidate_row)
    _assert_candidate_absorbable(candidate_row, branch_name=branch_name)
    closeout = closeout_task_branch(
        primary_root,
        branch_name=branch_name,
        current_root=current_root,
        target_path=target_path,
        archive_root=archive_root,
        expected_primary_branch=expected_primary_branch,
        promote_release=promote_release,
        delete=delete,
    )
    return _ExperimentWinnerAbsorptionResult(
        experiment_slug=slug,
        winner_candidate=candidate_name,
        branch_name=branch_name,
        evidence_refs=evidence_refs,
        closeout=closeout,
    )


def dispose_experiment_candidate(  # noqa: PLR0913
    primary_root: Path,
    *,
    experiment_slug: str,
    candidate: str,
    disposition: str,
    reason: str,
    evidence_refs: Sequence[str],
    current_root: Path | None = None,
    archive_root: Path | None = None,
    expected_primary_branch: str | None = None,
    retire_worktree: bool = False,
    archive_ref: bool = False,
    delete: bool = False,
) -> _ExperimentCandidateDispositionResult:
    """Record a non-winning candidate disposition and optionally run existing cleanup helpers."""
    slug = _require_experiment_slug(experiment_slug)
    candidate_name = _normalize_candidate_name(candidate)
    resolved_disposition = _normalize_disposition(disposition)
    resolved_reason = _require_reason(reason)
    resolved_evidence_refs = _normalize_evidence_refs(primary_root, evidence_refs)
    _assert_disposal_flags(
        retire_worktree=retire_worktree,
        archive_ref=archive_ref,
        delete=delete,
    )
    status = build_experiment_lane_status(
        primary_root,
        experiment_slug=slug,
        max_candidates=-1,
        max_evidence_refs_per_candidate=-1,
    )
    candidate_row = _require_candidate_row(status, candidate_name)
    branch_name = str(
        candidate_row.get('branch') or experiment_candidate_branch_name(slug, candidate_name)
    )
    payload = _disposition_payload(
        experiment_slug=slug,
        candidate=candidate_name,
        branch_name=branch_name,
        disposition=resolved_disposition,
        reason=resolved_reason,
        evidence_refs=resolved_evidence_refs,
        status_snapshot=candidate_row,
    )
    disposition_path = write_json_document_output(
        primary_root,
        experiment_candidate_disposition_ref(slug, candidate_name),
        payload,
        indent=2,
        ensure_ascii=True,
        sort_keys=True,
        encoding='utf-8',
    )

    retirement = None
    archive = None
    if retire_worktree:
        retirement = retire_task_worktree(
            primary_root,
            branch_name=branch_name,
            current_root=current_root,
            archive_root=archive_root,
            expected_primary_branch=expected_primary_branch,
            preserve_unlanded=True,
            delete=delete,
        )
    elif archive_ref:
        archive = archive_task_branch_refs(
            primary_root,
            branch_names=(branch_name,),
            current_root=current_root,
            archive_root=archive_root,
            expected_primary_branch=expected_primary_branch,
            delete=delete,
        )

    return _ExperimentCandidateDispositionResult(
        experiment_slug=slug,
        candidate=candidate_name,
        branch_name=branch_name,
        disposition=resolved_disposition,
        reason=resolved_reason,
        evidence_refs=resolved_evidence_refs,
        disposition_path=disposition_path,
        status_snapshot=candidate_row,
        retirement=retirement,
        archive=archive,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _require_candidate_row(
    status: Mapping[str, object],
    candidate_name: str,
) -> Mapping[str, object]:
    for row in _sequence(status.get('candidates')):
        candidate = _mapping(row)
        if str(candidate.get('candidate') or '') == candidate_name:
            return candidate
    slug = str(status.get('experiment_slug') or 'unknown')
    message = f'Experiment candidate not found: {candidate_name} in {slug}'
    raise RuntimeError(message)


def _assert_candidate_absorbable(
    candidate_row: Mapping[str, object],
    *,
    branch_name: str,
) -> None:
    policy_gaps = _text_tuple(candidate_row.get('policy_gaps'))
    if policy_gaps:
        message = (
            f'Experiment winner cannot be absorbed while policy gaps remain for {branch_name}: '
            f'{", ".join(policy_gaps)}'
        )
        raise RuntimeError(message)
    if bool(candidate_row.get('remote_publication_violation')):
        message = f'Experiment winner has forbidden remote candidate refs: {branch_name}'
        raise RuntimeError(message)
    if not bool(candidate_row.get('local_branch_present')):
        message = f'Experiment winner must have a local task branch before closeout: {branch_name}'
        raise RuntimeError(message)
    if not _candidate_evidence_refs(candidate_row):
        message = f'Experiment winner requires retained evidence before closeout: {branch_name}'
        raise RuntimeError(message)


def _candidate_evidence_refs(candidate_row: Mapping[str, object]) -> tuple[str, ...]:
    return _text_tuple(candidate_row.get('evidence_refs'))


def _normalize_candidate_name(value: str) -> str:
    text = normalize_experiment_slug(str(value or '').strip())
    if not text or text == 'unknown':
        raise ValueError('Experiment candidate name must be non-empty.')
    return text


def _require_experiment_slug(value: str) -> str:
    if not str(value or '').strip():
        raise ValueError('Experiment slug is required for mutation commands.')
    return normalize_experiment_slug(value)


def _normalize_disposition(value: str) -> str:
    text = str(value or '').strip().lower()
    if text not in ALLOWED_CANDIDATE_DISPOSITIONS:
        allowed = ', '.join(ALLOWED_CANDIDATE_DISPOSITIONS)
        raise ValueError(f'Experiment candidate disposition must be one of: {allowed}.')
    return text


def _require_reason(value: str) -> str:
    text = str(value or '').strip()
    if not text:
        raise ValueError('Experiment candidate disposition requires a non-empty reason.')
    return text


def _normalize_evidence_refs(
    primary_root: Path,
    evidence_refs: Sequence[str],
) -> tuple[str, ...]:
    refs = tuple(
        dict.fromkeys(str(item or '').strip() for item in evidence_refs if str(item or '').strip())
    )
    if not refs:
        raise ValueError('Experiment candidate disposition requires at least one evidence ref.')
    invalid = tuple(ref for ref in refs if not _is_experiment_evidence_ref(ref))
    if invalid:
        message = (
            'Experiment evidence refs must stay under var/artifacts/ or var/evidence/: '
            f'{", ".join(invalid)}'
        )
        raise ValueError(message)
    missing = tuple(ref for ref in refs if not (primary_root / ref).is_file())
    if missing:
        message = f'Experiment evidence refs do not exist: {", ".join(missing)}'
        raise RuntimeError(message)
    return refs


def _is_experiment_evidence_ref(value: str) -> bool:
    path = Path(value)
    if path.is_absolute() or '..' in path.parts:
        return False
    normalized = path.as_posix()
    return any(normalized.startswith(prefix) for prefix in _EXPERIMENT_EVIDENCE_PREFIXES)


def _assert_disposal_flags(
    *,
    retire_worktree: bool,
    archive_ref: bool,
    delete: bool,
) -> None:
    if retire_worktree and archive_ref:
        raise ValueError('Use either --retire-worktree or --archive-ref, not both.')
    if delete and not (retire_worktree or archive_ref):
        raise ValueError('--delete requires --retire-worktree or --archive-ref.')


def _disposition_payload(
    *,
    experiment_slug: str,
    candidate: str,
    branch_name: str,
    disposition: str,
    reason: str,
    evidence_refs: tuple[str, ...],
    status_snapshot: Mapping[str, object],
) -> Mapping[str, object]:
    return {
        'schema_version': EXPERIMENT_CANDIDATE_DISPOSITION_SCHEMA_VERSION,
        'generated_at': utc_now(),
        'experiment_slug': experiment_slug,
        'candidate': candidate,
        'branch_name': branch_name,
        'disposition': disposition,
        'reason': reason,
        'evidence_refs': evidence_refs,
        'status_snapshot': _candidate_snapshot(status_snapshot),
        'policy': {
            'candidate_branch_local_only': True,
            'delete_requires_explicit_flag': True,
            'disposition_required_before_cleanup': True,
        },
    }


def _candidate_snapshot(candidate_row: Mapping[str, object]) -> Mapping[str, object]:
    return {
        'candidate': str(candidate_row.get('candidate') or ''),
        'branch': str(candidate_row.get('branch') or ''),
        'head': str(candidate_row.get('head') or ''),
        'worktree_state': str(candidate_row.get('worktree_state') or ''),
        'evidence_state': str(candidate_row.get('evidence_state') or ''),
        'evidence_refs': _text_tuple(candidate_row.get('evidence_refs')),
        'policy_gaps': _text_tuple(candidate_row.get('policy_gaps')),
        'status': str(candidate_row.get('status') or ''),
        'recommended_action': str(candidate_row.get('recommended_action') or ''),
    }


def _decision_summary_dict(closeout: TaskBranchCloseoutResult) -> Mapping[str, object]:
    summary = closeout.decision_summary
    if summary is None:
        return {}
    return {
        'changed_paths': summary.changed_paths,
        'primary_record_paths': summary.primary_record_paths,
        'generated_artifact_paths': summary.generated_artifact_paths,
        'implementation_link_paths': summary.implementation_link_paths,
        'governance_doc_paths': summary.governance_doc_paths,
        'metadata_paths': summary.metadata_paths,
        'ledger_events': summary.ledger_events,
        'risk_labels': summary.risk_labels,
    }


def _archive_root(result: _ExperimentCandidateDispositionResult) -> str:
    if result.retirement is not None:
        return result.retirement.archive_result.archive_root.as_posix()
    if result.archive is not None:
        return result.archive.archive_root.as_posix()
    return ''


def _archived_ref_count(result: _ExperimentCandidateDispositionResult) -> int:
    if result.retirement is not None:
        return len(result.retirement.archive_result.archived_refs)
    if result.archive is not None:
        return len(result.archive.archived_refs)
    return 0


def _deleted_local_refs(result: _ExperimentCandidateDispositionResult) -> tuple[str, ...]:
    if result.retirement is not None:
        refs = result.retirement.archive_result.archived_refs
    elif result.archive is not None:
        refs = result.archive.archived_refs
    else:
        refs = ()
    return tuple(item.branch_name for item in refs if item.deleted)


def _operation_policy(
    *,
    mutates_worktrees: bool,
    mutates_branches: bool,
) -> Mapping[str, object]:
    return {
        'read_only': False,
        'mutates_worktrees': bool(mutates_worktrees),
        'mutates_branches': bool(mutates_branches),
        'mutates_openspec': False,
        'mutates_control_plane': False,
        'candidate_branches_local_only': True,
        'remote_candidate_publication_allowed': False,
    }


def _text_tuple(value: object) -> tuple[str, ...]:
    return tuple(str(item) for item in _sequence(value) if str(item or '').strip())


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}
