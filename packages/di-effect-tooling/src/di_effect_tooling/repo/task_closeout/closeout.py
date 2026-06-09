"""Task-closeout execution helpers.

Responsibility: integrate task branches and retire or archive their local worktree state.
Usage: import from repo helpers and scripts that execute explicit task-closeout flows.
Boundary: may mutate git/worktree state and execution authority only through tracked helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import subprocess
from pathlib import Path

from attrs import frozen

from di_effect_tooling.git.commands.refs import git_head_sha
from di_effect_tooling.git.commands.refs import git_is_dirty
from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.task_branch.archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.task_branch.archive import archive_task_branch_refs
from di_effect_tooling.repo.task_branch.integration.workflow import TaskBranchIntegrationResult
from di_effect_tooling.repo.task_branch.integration.workflow import integrate_task_branch
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_closeout.audit import build_audit_entry
from di_effect_tooling.repo.task_closeout.classification import integrated_replay_status
from di_effect_tooling.repo.task_closeout.command_contract import (
    task_branch_promote_preserved_worktree_command,
)
from di_effect_tooling.repo.task_execution.binding import task_worktree_execution_binding
from di_effect_tooling.repo.task_execution.replay import task_execution_replay_state
from di_effect_tooling.repo.task_execution.store.registry import execution_store_paths
from di_effect_tooling.repo.task_execution.store.registry import load_executions
from di_effect_tooling.repo.task_execution.transition_context import (
    resolve_task_execution_transition_rows,
)
from di_effect_tooling.repo.task_execution.transitions import record_task_execution_state
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope
from di_effect_tooling.repo.task_worktree.handoff.task import handoff_dirty_task_worktree
from di_effect_tooling.repo.task_worktree.linked_checkout.paths import find_active_branch_worktree
from di_effect_tooling.repo.task_worktree.linked_checkout.paths import same_path
from di_effect_tooling.repo.task_worktree.primary.repair import prune_git_worktrees
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import list_git_worktrees
from di_effect_tooling.repo.task_worktree.retirement import TaskWorktreeRetirementResult
from di_effect_tooling.repo.task_worktree.retirement import retire_task_worktree

# ============================================================================
# Types and Constants
# ============================================================================

_PRIMARY_DECISION_RECORD_RE = re.compile(
    r'^docs/decisions/(?P<family>adr|dec)/(accepted|archive)/(?P=family)-\d{3}-[a-z0-9-]+\.md$'
)
_LEDGER_ROW_RE = re.compile(
    r'^\|\s*(?P<version>\d+\.\d+)\s*\|\s*'
    r'(?P<date>\d{4}-\d{2}-\d{2})\s*\|\s*'
    r'(?P<change_class>[^|]+?)\s*\|\s*'
    r'(?P<authority_delta>[^|]+?)\s*\|'
)
_H1_RECORD_RE = re.compile(r'^#\s+(?P<record_id>(ADR|DEC)-\d{3}):', re.MULTILINE)
_DECISION_GENERATED_ARTIFACT_PATHS = {
    'docs/decisions/adr/adr-index.md',
    'docs/decisions/adr/adr-dependency-map.md',
    'docs/decisions/dec/dec-index.md',
    'docs/decisions/dec/dec-dependency-map.md',
    'docs/_generated/decision-changelog.md',
    'docs/_generated/decision-graph.md',
}
_DECISION_IMPLEMENTATION_LINK_PATHS = {
    'docs/decisions/adr/adr-code-links.md',
    'docs/decisions/dec/dec-code-links.md',
}
_DECISION_GOVERNANCE_DOC_PATHS = {
    'docs/decisions/adr/README.md',
    'docs/decisions/dec/README.md',
    'docs/decisions/adr/templates/adr-template.md',
    'docs/decisions/dec/templates/dec-template.md',
    'docs/guides/reference/decision-record-operating-model.md',
    'docs/operations/decision-record-system-audit.md',
    'docs/operations/decision-record-closeout-plan.md',
}
_DECISION_METADATA_PATHS = {
    'docs/_meta/registry.toml',
    'docs/_meta/catalog.json',
    'docs/_meta/collections.toml',
    'docs/_generated/all_docs.rst',
}
_RECORD_ID_FILENAME_PARTS = 2

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskCloseoutDecisionSummary:
    """Decision-record surface summary for one local task closeout."""

    base_ref: str
    head_ref: str
    changed_paths: tuple[str, ...]
    primary_record_paths: tuple[str, ...]
    generated_artifact_paths: tuple[str, ...]
    implementation_link_paths: tuple[str, ...]
    governance_doc_paths: tuple[str, ...]
    metadata_paths: tuple[str, ...]
    ledger_events: tuple[str, ...]
    risk_labels: tuple[str, ...]


@frozen
class TaskBranchCloseoutResult:
    """Structured result for one explicit task-closeout run."""

    branch_name: str
    integration_result: TaskBranchIntegrationResult | None
    retirement_result: TaskWorktreeRetirementResult | None
    archive_result: TaskBranchRefArchiveBatchResult | None
    primary_status: PrimaryWorktreeStatus
    preserved_branch: str = ''
    preserved_worktree_path: Path | None = None
    bootstrap: TaskWorktreeBootstrapResult | None = None
    scope: DirtyWorktreeScope | None = None
    decision_summary: TaskCloseoutDecisionSummary | None = None


def summarize_decision_closeout(
    root: Path,
    *,
    base_ref: str,
    head_ref: str = 'HEAD',
) -> TaskCloseoutDecisionSummary:
    """Summarize ADR/DEC decision surfaces changed by one closeout diff."""
    changed_paths = tuple(_decision_surface_paths(_git_changed_paths(root, base_ref, head_ref)))
    primary_record_paths = tuple(path for path in changed_paths if _is_primary_record_path(path))
    generated_artifact_paths = tuple(
        path for path in changed_paths if _is_generated_decision_artifact_path(path)
    )
    implementation_link_paths = tuple(
        path for path in changed_paths if _is_implementation_link_path(path)
    )
    governance_doc_paths = tuple(
        path for path in changed_paths if _is_decision_governance_doc_path(path)
    )
    metadata_paths = tuple(path for path in changed_paths if _is_decision_metadata_path(path))
    ledger_events = tuple(
        event
        for event in [
            _latest_ledger_event(root, head_ref=head_ref, rel_path=path)
            for path in primary_record_paths
        ]
        if event
    )
    return TaskCloseoutDecisionSummary(
        base_ref=base_ref,
        head_ref=head_ref,
        changed_paths=changed_paths,
        primary_record_paths=primary_record_paths,
        generated_artifact_paths=generated_artifact_paths,
        implementation_link_paths=implementation_link_paths,
        governance_doc_paths=governance_doc_paths,
        metadata_paths=metadata_paths,
        ledger_events=ledger_events,
        risk_labels=_decision_risk_labels(
            primary_record_paths=primary_record_paths,
            generated_artifact_paths=generated_artifact_paths,
            implementation_link_paths=implementation_link_paths,
            governance_doc_paths=governance_doc_paths,
            metadata_paths=metadata_paths,
            ledger_events=ledger_events,
        ),
    )


def closeout_task_branch(
    root: Path,
    *,
    branch_name: object,
    current_root: Path | None = None,
    target_path: Path | None = None,
    archive_root: Path | None = None,
    expected_primary_branch: str | None = None,
    promote_release: bool = False,
    delete: bool = False,
) -> TaskBranchCloseoutResult:
    """Integrate and cleanly close out one local task branch."""
    normalized_branch = normalize_task_branch_name(branch_name)
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    primary_root = status.primary_worktree.path.resolve()
    prune_git_worktrees(primary_root)
    pre_closeout_head = git_head_sha(primary_root) or 'HEAD'
    active_worktree_info = find_active_branch_worktree(
        list_git_worktrees(primary_root),
        normalized_branch,
    )
    active_worktree = active_worktree_info.path.resolve() if active_worktree_info else None
    if active_worktree is not None and same_path(status.current_root, active_worktree):
        message = (
            f'Task closeout for {normalized_branch} must run from the primary checkout or another linked worktree. '
            f'The target worktree cannot remove the current checkout: {active_worktree.as_posix()}'
        )
        raise RuntimeError(message)
    audit_entry = _assert_closeout_ready(
        primary_root,
        branch_name=normalized_branch,
        primary_branch=status.expected_branch,
        worktree_path=active_worktree,
        worktree_locked=bool(active_worktree_info and active_worktree_info.is_locked),
        worktree_lock_reason=str(active_worktree_info.lock_reason if active_worktree_info else ''),
        current_root=status.current_root,
    )

    integration_result = None
    landed_in_primary = audit_entry.landed_in_primary
    if not landed_in_primary:
        integration_result = integrate_task_branch(
            primary_root,
            source_branch=normalized_branch,
            current_root=status.current_root,
            target_path=target_path,
            expected_primary_branch=status.expected_branch,
            promote_release=promote_release,
            push=False,
        )
        status = integration_result.primary_status
        primary_root = status.primary_worktree.path.resolve()

    active_worktree_info = find_active_branch_worktree(
        list_git_worktrees(primary_root),
        normalized_branch,
    )
    active_worktree = active_worktree_info.path.resolve() if active_worktree_info else None
    retirement_result = None
    archive_result = None
    preserved_branch = ''
    preserved_worktree_path = None
    bootstrap = None
    scope = None
    if active_worktree is not None:
        if audit_entry.worktree_dirty is True and audit_entry.landed_in_primary:
            handoff_result = handoff_dirty_task_worktree(
                primary_root,
                source_branch=normalized_branch,
                current_root=status.current_root,
                archive_root=archive_root,
                expected_primary_branch=status.expected_branch,
                drop_source=True,
                retire_source=True,
                delete=delete,
            )
            retirement_result = handoff_result.retirement_result
            if retirement_result is None:
                message = 'Task closeout did not retire the landed source worktree: {0}'
                raise RuntimeError(message.format(normalized_branch))
            final_status = retirement_result.archive_result.primary_status
            preserved_branch = handoff_result.task_branch
            preserved_worktree_path = handoff_result.worktree_path
            bootstrap = handoff_result.bootstrap
            scope = handoff_result.scope
        else:
            retirement_result = retire_task_worktree(
                primary_root,
                branch_name=normalized_branch,
                current_root=status.current_root,
                archive_root=archive_root,
                expected_primary_branch=status.expected_branch,
                preserve_unlanded=integration_result is not None,
                delete=delete,
            )
            final_status = retirement_result.archive_result.primary_status
    else:
        archive_result = archive_task_branch_refs(
            primary_root,
            branch_names=(normalized_branch,),
            current_root=status.current_root,
            archive_root=archive_root,
            expected_primary_branch=status.expected_branch,
            delete=delete,
        )
        final_status = archive_result.primary_status
    _record_closeout_execution_transition(
        primary_root,
        audit_entry=audit_entry,
        primary_branch=final_status.expected_branch,
        task_branch=preserved_branch or audit_entry.branch_name,
        worktree_path=preserved_worktree_path,
        disposition=('preserved' if preserved_branch else 'integrated'),
    )
    decision_summary = summarize_decision_closeout(
        primary_root,
        base_ref=pre_closeout_head,
        head_ref='HEAD',
    )
    return TaskBranchCloseoutResult(
        branch_name=normalized_branch,
        integration_result=integration_result,
        retirement_result=retirement_result,
        archive_result=archive_result,
        primary_status=final_status,
        preserved_branch=preserved_branch,
        preserved_worktree_path=preserved_worktree_path,
        bootstrap=bootstrap,
        scope=scope,
        decision_summary=decision_summary,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _assert_closeout_ready(
    root: Path,
    *,
    branch_name: str,
    primary_branch: str,
    worktree_path: Path | None,
    worktree_locked: bool = False,
    worktree_lock_reason: str = '',
    current_root: Path | None = None,
) -> TaskCloseoutAuditEntry:
    if not git_ref_exists(root, f'refs/heads/{branch_name}'):
        message = f'Task branch does not exist locally: {branch_name}'
        raise RuntimeError(message)
    executions = load_executions(root=root)
    dirty = None
    if worktree_path is not None:
        dirty = git_is_dirty(worktree_path)
        if dirty is None:
            message = (
                f'Unable to determine whether task worktree is dirty: {worktree_path.as_posix()}'
            )
            raise RuntimeError(message)
    audit_entry = build_audit_entry(
        root,
        branch_name=branch_name,
        primary_branch=primary_branch,
        worktree_path=worktree_path,
        worktree_locked=worktree_locked,
        worktree_lock_reason=worktree_lock_reason,
        current_root=current_root,
        executions=executions,
    )
    if _should_reconcile_closeout_entry(audit_entry):
        _reconcile_closeout_execution_authority(
            root,
            branch_name=branch_name,
            current_root=current_root,
            expected_primary_branch=primary_branch,
        )
        executions = load_executions(root=root)
        audit_entry = build_audit_entry(
            root,
            branch_name=branch_name,
            primary_branch=primary_branch,
            worktree_path=worktree_path,
            worktree_locked=worktree_locked,
            worktree_lock_reason=worktree_lock_reason,
            current_root=current_root,
            executions=executions,
        )
    if audit_entry.classification == 'review':
        message = (
            'Task branch requires manual review before closeout: {}. '
            'reason_codes={}; branch_to_primary_unique_count={}; '
            'primary_to_branch_unique_count={}'
        ).format(
            branch_name,
            ','.join(audit_entry.reason_codes),
            audit_entry.branch_to_primary_unique_count,
            audit_entry.primary_to_branch_unique_count,
        )
        raise RuntimeError(message)
    if audit_entry.classification == 'preserved_local_state':
        message = (
            'Task branch requires preserved-state promotion before closeout: {}. Use {}.'
        ).format(
            branch_name,
            audit_entry.recommended_command
            or task_branch_promote_preserved_worktree_command(branch_name),
        )
        raise RuntimeError(message)
    _raise_if_retained_worktree(audit_entry, branch_name=branch_name)
    if dirty:
        message = (
            f'Task worktree is dirty for {branch_name}: {worktree_path.as_posix() if worktree_path is not None else branch_name}. '
            'Commit, hand off, or preserve the changes before closeout.'
        )
        if audit_entry.landed_in_primary and audit_entry.classification == 'active_local_state':
            return audit_entry
        raise RuntimeError(message)
    return audit_entry


def _raise_if_retained_worktree(
    audit_entry: TaskCloseoutAuditEntry,
    *,
    branch_name: str,
) -> None:
    if audit_entry.classification != 'retained_worktree':
        return
    detail = str(audit_entry.worktree_lock_reason or '').strip()
    message = (
        f'Task worktree is explicitly retained for {branch_name}; '
        'unlock it before closeout retirement.'
    )
    if detail:
        message = f'{message} reason={detail}'
    raise RuntimeError(message)


def _record_closeout_execution_transition(
    root: Path,
    *,
    audit_entry: TaskCloseoutAuditEntry,
    primary_branch: str,
    task_branch: str,
    worktree_path: Path | None,
    disposition: str,
) -> None:
    if not audit_entry.task_id:
        return
    record_task_execution_state(
        audit_entry.task_id,
        disposition=disposition,
        binding=task_worktree_execution_binding(
            task_branch=task_branch,
            primary_root=root,
            primary_expected_branch=primary_branch,
            worktree_path=worktree_path,
        ),
        replay=task_execution_replay_state(
            status=integrated_replay_status(
                audit_entry.replay_status,
                landed_in_primary=audit_entry.landed_in_primary,
            ),
            conflict_paths=audit_entry.replay_conflict_paths,
            failure_detail=str(audit_entry.replay_failure_detail or ''),
        ),
        explicit_execution_id=audit_entry.execution_id,
        transitions=resolve_task_execution_transition_rows(
            audit_entry.task_id,
            root=root,
        ),
        store=execution_store_paths(root),
        create_missing=True,
    )


def _should_reconcile_closeout_entry(audit_entry: TaskCloseoutAuditEntry) -> bool:
    return (
        audit_entry.execution_id == ''
        and audit_entry.landed_in_primary
        and audit_entry.worktree_dirty is True
        and audit_entry.classification == 'review'
        and 'execution_reconciliation_required' in audit_entry.reason_codes
    )


def _reconcile_closeout_execution_authority(
    root: Path,
    *,
    branch_name: str,
    current_root: Path | None,
    expected_primary_branch: str,
) -> None:
    from di_effect_tooling.repo.task_execution.reconcile import reconcile_task_executions

    reconcile_task_executions(
        root,
        branch_names=(branch_name,),
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )


def _git_changed_paths(root: Path, base_ref: str, head_ref: str) -> list[str]:
    result = run_command(
        ['git', 'diff', '--name-only', base_ref, head_ref],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )
    if not command_ok(result):
        return []
    return [line.strip() for line in command_stdout(result).splitlines() if line.strip()]


def _decision_surface_paths(paths: list[str]) -> list[str]:
    return sorted(
        path
        for path in paths
        if _is_primary_record_path(path)
        or _is_generated_decision_artifact_path(path)
        or _is_implementation_link_path(path)
        or _is_decision_governance_doc_path(path)
        or _is_decision_metadata_path(path)
    )


def _is_primary_record_path(path: str) -> bool:
    return bool(_PRIMARY_DECISION_RECORD_RE.match(path))


def _is_generated_decision_artifact_path(path: str) -> bool:
    return path in _DECISION_GENERATED_ARTIFACT_PATHS


def _is_implementation_link_path(path: str) -> bool:
    return path in _DECISION_IMPLEMENTATION_LINK_PATHS


def _is_decision_governance_doc_path(path: str) -> bool:
    return path in _DECISION_GOVERNANCE_DOC_PATHS


def _is_decision_metadata_path(path: str) -> bool:
    return path in _DECISION_METADATA_PATHS


def _latest_ledger_event(root: Path, *, head_ref: str, rel_path: str) -> str:
    text = _git_show_text(root, head_ref=head_ref, rel_path=rel_path)
    if not text:
        return ''
    record_id = _record_id_from_text(text) or _record_id_from_path(rel_path)
    for line in _ledger_section_lines(text):
        match = _LEDGER_ROW_RE.match(line)
        if match is None:
            continue
        return '{} {} {} {}: {}'.format(
            record_id,
            match.group('version').strip(),
            match.group('date').strip(),
            match.group('change_class').strip(),
            match.group('authority_delta').strip(),
        )
    return ''


def _git_show_text(root: Path, *, head_ref: str, rel_path: str) -> str:
    result = run_command(
        ['git', 'show', f'{head_ref}:{rel_path}'],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        encoding='utf-8',
    )
    if not command_ok(result):
        return ''
    return command_stdout(result)


def _record_id_from_text(text: str) -> str:
    match = _H1_RECORD_RE.search(text)
    return match.group('record_id') if match is not None else ''


def _record_id_from_path(rel_path: str) -> str:
    name = Path(rel_path).name
    parts = name.split('-', _RECORD_ID_FILENAME_PARTS)
    if len(parts) < _RECORD_ID_FILENAME_PARTS:
        return ''
    return f'{parts[0].upper()}-{parts[1]}'


def _ledger_section_lines(text: str) -> list[str]:
    heading = '## Decision Change Ledger'
    if heading not in text:
        return []
    section = text.split(heading, 1)[1]
    lines = []
    for line in section.splitlines():
        if line.startswith('## '):
            break
        if line.startswith('|'):
            lines.append(line)
    return lines


def _decision_risk_labels(
    *,
    primary_record_paths: tuple[str, ...],
    generated_artifact_paths: tuple[str, ...],
    implementation_link_paths: tuple[str, ...],
    governance_doc_paths: tuple[str, ...],
    metadata_paths: tuple[str, ...],
    ledger_events: tuple[str, ...],
) -> tuple[str, ...]:
    labels: list[str] = []
    if primary_record_paths:
        labels.append('primary-record-change')
    if ledger_events:
        labels.append('decision-ledger-change')
    if implementation_link_paths:
        labels.append('implementation-link-change')
    if generated_artifact_paths:
        labels.append('generated-artifact-change')
    if governance_doc_paths:
        labels.append('decision-governance-doc-change')
    if metadata_paths:
        labels.append('decision-metadata-change')
    if not labels:
        labels.append('no-decision-surface-change')
    return tuple(labels)
