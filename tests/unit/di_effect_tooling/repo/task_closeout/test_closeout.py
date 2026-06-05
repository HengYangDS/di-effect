"""Tests for di_effect_tooling.repo.task_closeout.closeout."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path

import pytest

import di_effect_tooling.repo.task_closeout.audit as audit_module
import di_effect_tooling.repo.task_closeout.closeout as closeout_module
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry
from tests._task_support import add_task_worktree
from tests._task_support import create_task_branch
from tests._task_support import init_repo
from tests._task_support import run_git

# ============================================================================
# Tests
# ============================================================================


def test_closeout_task_branch_retires_landed_clean_worktree(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')
    archive_root = tmp_path / 'archive'

    result = closeout_module.closeout_task_branch(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.integration_result is None
    assert result.retirement_result is not None
    assert result.archive_result is None
    assert not task_worktree.exists()
    deleted_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_closeout_task_branch_preserves_landed_dirty_worktree(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')
    archive_root = tmp_path / 'archive'
    (task_worktree / 'README.md').write_text('dirty\n', encoding='utf-8')

    result = closeout_module.closeout_task_branch(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.integration_result is None
    assert result.retirement_result is not None
    assert result.archive_result is None
    assert result.preserved_branch.startswith('task/demo-handoff-')
    assert result.preserved_worktree_path is not None
    assert result.preserved_worktree_path.exists()
    assert result.retirement_result.archive_result.archive_root == archive_root.resolve()
    assert result.scope is not None
    assert result.scope.tracked_paths == ('README.md',)
    assert (result.preserved_worktree_path / 'README.md').read_text(encoding='utf-8') == 'dirty\n'
    assert not task_worktree.exists()
    deleted_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0
    preserved_ref = run_git(repo, 'rev-parse', '--verify', result.preserved_branch, check=False)
    assert preserved_ref.returncode == 0


def test_closeout_task_branch_rejects_locked_landed_worktree(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')
    run_git(
        repo,
        'worktree',
        'lock',
        '--reason',
        'retained for external validation',
        str(task_worktree),
    )

    with pytest.raises(RuntimeError, match='explicitly retained'):
        closeout_module.closeout_task_branch(repo, branch_name='demo', delete=True)

    assert task_worktree.exists()
    retained_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert retained_ref.returncode == 0


def test_closeout_task_branch_prunes_stale_worktree_metadata_before_archiving(
    tmp_path: Path,
) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')
    archive_root = tmp_path / 'archive'
    shutil.rmtree(task_worktree)

    result = closeout_module.closeout_task_branch(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.integration_result is None
    assert result.retirement_result is None
    assert result.archive_result is not None
    deleted_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_closeout_task_branch_integrates_and_retires_clean_unlanded_worktree(
    tmp_path: Path,
) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    archive_root = tmp_path / 'archive'

    result = closeout_module.closeout_task_branch(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.integration_result is not None
    assert result.retirement_result is not None
    assert result.archive_result is None
    assert result.primary_status.expected_branch == 'dev'
    assert len(result.integration_result.replayed_commits) == 1
    assert result.integration_result.integration_worktree_path.exists()
    assert not task_worktree.exists()
    assert (repo / 'README.md').read_text(encoding='utf-8') == 'task branch\n'
    deleted_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_closeout_task_branch_retires_source_when_replay_commit_is_already_absorbed(
    tmp_path: Path,
) -> None:
    repo = init_repo(tmp_path)
    run_git(repo, 'checkout', '-b', 'task/demo')
    (repo / 'README.md').write_text('absorbed\n', encoding='utf-8')
    (repo / 'guide.md').write_text('guide\n', encoding='utf-8')
    run_git(repo, 'add', 'README.md', 'guide.md')
    run_git(repo, 'commit', '-m', 'combined task effect')
    run_git(repo, 'checkout', 'dev')
    (repo / 'README.md').write_text('absorbed\n', encoding='utf-8')
    run_git(repo, 'commit', '-am', 'absorb readme effect')
    (repo / 'guide.md').write_text('guide\n', encoding='utf-8')
    run_git(repo, 'add', 'guide.md')
    run_git(repo, 'commit', '-m', 'absorb guide effect')
    task_worktree = add_task_worktree(repo, tmp_path)
    archive_root = tmp_path / 'archive'

    result = closeout_module.closeout_task_branch(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.integration_result is not None
    assert result.retirement_result is not None
    assert result.archive_result is None
    assert not task_worktree.exists()
    assert (repo / 'README.md').read_text(encoding='utf-8') == 'absorbed\n'
    assert (repo / 'guide.md').read_text(encoding='utf-8') == 'guide\n'
    deleted_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_closeout_task_branch_archive_landed_ref_only_branch(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_head = run_git(repo, 'rev-parse', 'task/demo').stdout.strip()
    run_git(repo, 'cherry-pick', task_head)
    archive_root = tmp_path / 'archive'

    result = closeout_module.closeout_task_branch(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.integration_result is None
    assert result.retirement_result is None
    assert result.archive_result is not None
    deleted_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_closeout_task_branch_rejects_current_target_worktree(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')

    with pytest.raises(
        RuntimeError, match='must run from the primary checkout or another linked worktree'
    ):
        closeout_module.closeout_task_branch(
            repo,
            branch_name='demo',
            current_root=task_worktree,
        )


def test_closeout_task_branch_rejects_manual_review_candidate(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    add_task_worktree(repo, tmp_path)
    monkeypatch.setattr(
        audit_module,
        '_branch_divergence_counts',
        lambda *args, **kwargs: (16, 51),
    )

    with pytest.raises(RuntimeError, match='requires manual review before closeout'):
        closeout_module.closeout_task_branch(
            repo,
            branch_name='demo',
        )


def test_record_closeout_execution_transition_forwards_resolved_transitions(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    worktree = tmp_path / 'repo-task-demo'
    calls = {}
    transitions = [
        {
            'id': 'transition.commit.repo.kernel',
            'stage': 'commit',
            'reuse_decision': 'extract',
            'subject_ids': ['repo.kernel'],
            'compaction_required': True,
        }
    ]
    audit_entry = TaskCloseoutAuditEntry(
        branch_name='task/demo',
        branch_head='deadbeef',
        has_active_worktree=True,
        worktree_path=worktree.resolve(),
        worktree_dirty=False,
        landed_in_primary=True,
        classification='ready_to_retire',
        branch_to_primary_unique_count=0,
        primary_to_branch_unique_count=0,
        reason_codes=(),
        recommended_command='closeout',
        task_id='demo',
        execution_id='exec-1',
        replay_status='replayed',
    )

    def _fake_resolve(task_id: str, *, root: Path) -> object:
        calls['resolve'] = (task_id, root)
        return transitions

    def _fake_record(*args: object, **kwargs: object) -> object:
        calls['record'] = (args, kwargs)
        return {'execution_id': 'exec-1', 'disposition': kwargs['disposition']}

    monkeypatch.setattr(closeout_module, 'resolve_task_execution_transition_rows', _fake_resolve)
    monkeypatch.setattr(closeout_module, 'record_task_execution_state', _fake_record)

    closeout_module._record_closeout_execution_transition(  # noqa: SLF001
        primary,
        audit_entry=audit_entry,
        primary_branch='dev',
        task_branch='task/demo',
        worktree_path=worktree,
        disposition='integrated',
    )

    assert calls['resolve'] == ('demo', primary)
    assert calls['record'][0] == ('demo',)
    assert calls['record'][1]['explicit_execution_id'] == 'exec-1'
    assert calls['record'][1]['binding'].task_branch == 'task/demo'
    assert calls['record'][1]['binding'].checkout_root == str(worktree.resolve())
    assert calls['record'][1]['transitions'] == transitions


def test_summarize_decision_closeout_classifies_decision_surfaces(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        closeout_module,
        '_git_changed_paths',
        lambda *args, **kwargs: [
            'docs/dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md',
            'docs/dec/dec-code-links.md',
            'docs/_generated/decision-graph.md',
            'docs/guides/reference/decision-record-operating-model.md',
            'packages/example.py',
        ],
    )
    monkeypatch.setattr(
        closeout_module,
        '_git_show_text',
        lambda *args, **kwargs: '\n'.join(
            [
                '# DEC-009: Worktree-First Local Collaboration and GitLab Projection',
                '',
                '## Decision Change Ledger',
                '',
                '| Version | Date       | Change Class | Authority Delta                         | Impact                                                         | Evidence |',
                '| ------- | ---------- | ------------ | --------------------------------------- | -------------------------------------------------------------- | -------- |',
                '| 1.4     | 2026-05-14 | Mechanized   | Mechanize stale-lease takeover evidence | Binds the ruling to enforcement, generated surfaces, or proof. | tests    |',
            ]
        ),
    )

    summary = closeout_module.summarize_decision_closeout(
        tmp_path,
        base_ref='base',
        head_ref='HEAD',
    )

    assert summary.primary_record_paths == (
        'docs/dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md',
    )
    assert summary.implementation_link_paths == ('docs/dec/dec-code-links.md',)
    assert summary.generated_artifact_paths == ('docs/_generated/decision-graph.md',)
    assert summary.governance_doc_paths == (
        'docs/guides/reference/decision-record-operating-model.md',
    )
    assert summary.ledger_events == (
        'DEC-009 1.4 2026-05-14 Mechanized: Mechanize stale-lease takeover evidence',
    )
    assert summary.risk_labels == (
        'primary-record-change',
        'decision-ledger-change',
        'implementation-link-change',
        'generated-artifact-change',
        'decision-governance-doc-change',
    )
