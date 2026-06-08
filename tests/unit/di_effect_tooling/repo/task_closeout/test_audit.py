"""Tests for di_effect_tooling.repo.task_closeout.audit."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path

import pytest

import di_effect_tooling.repo.task_closeout.audit as audit_module
from tests._task_git_lifecycle import add_task_worktree
from tests._task_git_lifecycle import create_task_branch
from tests._task_git_lifecycle import init_repo
from tests._task_git_lifecycle import run_git

# ============================================================================
# Private Helpers
# ============================================================================


def _entry(result: object, branch_name: str) -> object:
    return next(item for item in result.entries if item.branch_name == branch_name)


# ============================================================================
# Tests
# ============================================================================


def test_audit_task_closeout_marks_landed_clean_worktree_ready_to_retire(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')

    result = audit_module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'ready_to_retire'
    assert entry.has_active_worktree is True
    assert entry.worktree_dirty is False
    assert entry.landed_in_primary is True
    assert 'di-effect repo task-branch closeout task/demo' in str(entry.recommended_command)


def test_audit_task_closeout_marks_locked_landed_worktree_retained(tmp_path: Path) -> None:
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

    result = audit_module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'retained_worktree'
    assert entry.has_active_worktree is True
    assert entry.worktree_dirty is False
    assert entry.worktree_locked is True
    assert entry.worktree_lock_reason == 'retained for external validation'
    assert entry.landed_in_primary is True
    assert 'locked_worktree' in entry.reason_codes
    assert 'retained_worktree_lock' in entry.reason_codes
    assert entry.recommended_command is None


def test_audit_task_closeout_marks_clean_unlanded_worktree_ready_to_close(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    add_task_worktree(repo, tmp_path)

    result = audit_module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'ready_to_close'
    assert entry.has_active_worktree is True
    assert entry.worktree_dirty is False
    assert entry.landed_in_primary is False
    assert 'unlanded_in_primary' in entry.reason_codes


def test_audit_task_closeout_marks_multi_change_worktree_review(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    run_git(repo, 'checkout', 'task/demo')
    (repo / 'openspec' / 'changes' / 'change-a').mkdir(parents=True, exist_ok=True)
    (repo / 'openspec' / 'changes' / 'change-b').mkdir(parents=True, exist_ok=True)
    (repo / 'openspec' / 'changes' / 'change-a' / '.openspec.yaml').write_text(
        'schema: change\ncreated: 2026-04-01\n',
        encoding='utf-8',
    )
    (repo / 'openspec' / 'changes' / 'change-b' / '.openspec.yaml').write_text(
        'schema: change\ncreated: 2026-04-01\n',
        encoding='utf-8',
    )
    run_git(repo, 'add', 'openspec')
    run_git(repo, 'commit', '-m', 'add multiple active changes')
    run_git(repo, 'checkout', 'dev')
    add_task_worktree(repo, tmp_path)

    result = audit_module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'review'
    assert 'multiple_active_changes' in entry.reason_codes
    assert 'manual_scope_review_required' in entry.reason_codes


def test_audit_task_closeout_ignores_primary_owned_active_changes(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    (repo / 'openspec' / 'changes' / 'primary-a').mkdir(parents=True, exist_ok=True)
    (repo / 'openspec' / 'changes' / 'primary-b').mkdir(parents=True, exist_ok=True)
    (repo / 'openspec' / 'changes' / 'primary-a' / '.openspec.yaml').write_text(
        'schema: change\ncreated: 2026-04-01\n',
        encoding='utf-8',
    )
    (repo / 'openspec' / 'changes' / 'primary-b' / '.openspec.yaml').write_text(
        'schema: change\ncreated: 2026-04-01\n',
        encoding='utf-8',
    )
    run_git(repo, 'add', 'openspec')
    run_git(repo, 'commit', '-m', 'primary active changes')
    create_task_branch(repo)
    add_task_worktree(repo, tmp_path)

    result = audit_module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'ready_to_close'
    assert 'multiple_active_changes' not in entry.reason_codes
    assert 'manual_scope_review_required' not in entry.reason_codes


def test_audit_task_closeout_ignores_changes_root_workflow_docs(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    run_git(repo, 'checkout', 'task/demo')
    (repo / 'openspec' / 'changes').mkdir(parents=True, exist_ok=True)
    (repo / 'openspec' / 'changes' / 'README.md').write_text('# Changes\n', encoding='utf-8')
    (repo / 'openspec' / 'changes' / 'template.md').write_text('# Template\n', encoding='utf-8')
    run_git(repo, 'add', 'openspec')
    run_git(repo, 'commit', '-m', 'update changes workflow docs')
    run_git(repo, 'checkout', 'dev')
    add_task_worktree(repo, tmp_path)

    result = audit_module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'ready_to_close'
    assert 'multiple_active_changes' not in entry.reason_codes
    assert 'manual_scope_review_required' not in entry.reason_codes


def test_audit_task_closeout_marks_high_divergence_review(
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

    result = audit_module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'review'
    assert 'high_unique_commit_count' in entry.reason_codes
    assert 'high_primary_drift' in entry.reason_codes
    assert 'manual_rebase_review_required' in entry.reason_codes


def test_audit_task_closeout_marks_landed_ref_only_branch_ready_to_archive(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_head = run_git(repo, 'rev-parse', 'task/demo').stdout.strip()
    run_git(repo, 'cherry-pick', task_head)

    result = audit_module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'ready_to_archive_ref'
    assert entry.has_active_worktree is False
    assert entry.landed_in_primary is True


def test_audit_task_closeout_keeps_landed_dirty_worktree_in_review_until_reconciled(
    tmp_path: Path,
) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')
    (task_worktree / 'README.md').write_text('dirty\n', encoding='utf-8')

    result = audit_module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'review'
    assert entry.worktree_dirty is True
    assert 'manual_cleanup_required' in entry.reason_codes
    assert 'reconcile-executions task/demo' in str(entry.recommended_command)


def test_audit_task_closeout_treats_prunable_worktree_as_ref_only(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')
    shutil.rmtree(task_worktree)

    result = audit_module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'ready_to_archive_ref'
    assert entry.has_active_worktree is False
    assert entry.worktree_dirty is None
    assert 'prunable_worktree_metadata' in entry.reason_codes
