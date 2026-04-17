"""Tests for di_effect_tooling.repo.task_closeout."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
from pathlib import Path

import pytest

import di_effect_tooling.repo.task_closeout as module

# ============================================================================
# Helpers
# ============================================================================


def _run_git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ['git', *args],
        cwd=root,
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )


def _init_repo(tmp_path: Path) -> Path:
    repo = tmp_path / 'di-effect'
    repo.mkdir(parents=True, exist_ok=True)
    _run_git(repo, 'init')
    _run_git(repo, 'config', 'user.email', 'test@example.com')
    _run_git(repo, 'config', 'user.name', 'Test User')
    (repo / 'README.md').write_text('base\n', encoding='utf-8')
    _run_git(repo, 'add', 'README.md')
    _run_git(repo, 'commit', '-m', 'init')
    _run_git(repo, 'branch', '-M', 'dev')
    head = _run_git(repo, 'rev-parse', 'HEAD').stdout.strip()
    _run_git(repo, 'branch', 'master', head)
    _run_git(repo, 'branch', 'integration/dev', head)
    return repo


def _create_task_branch(repo: Path, *, branch_name: str = 'task/demo') -> None:
    _run_git(repo, 'checkout', '-b', branch_name)
    (repo / 'README.md').write_text('task branch\n', encoding='utf-8')
    _run_git(repo, 'commit', '-am', 'task branch commit')
    _run_git(repo, 'checkout', 'dev')


def _add_task_worktree(repo: Path, tmp_path: Path, *, branch_name: str = 'task/demo') -> Path:
    task_worktree = tmp_path / 'di-effect-task-demo'
    _run_git(repo, 'worktree', 'add', str(task_worktree), branch_name)
    return task_worktree


def _sync_promotion_path(repo: Path) -> None:
    head = _run_git(repo, 'rev-parse', 'dev').stdout.strip()
    _run_git(repo, 'branch', '-f', 'master', head)
    _run_git(repo, 'branch', '-f', 'integration/dev', head)


def _entry(result, branch_name: str):
    return next(item for item in result.entries if item.branch_name == branch_name)


# ============================================================================
# Tests
# ============================================================================


def test_audit_task_closeout_marks_landed_clean_worktree_ready_to_retire(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    _add_task_worktree(repo, tmp_path)
    _run_git(repo, 'merge', '--ff-only', 'task/demo')

    result = module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'ready_to_retire'
    assert entry.has_active_worktree is True
    assert entry.worktree_dirty is False
    assert entry.landed_in_primary is True
    assert 'closeout_task_branch task/demo' in str(entry.recommended_command)


def test_audit_task_closeout_marks_clean_unlanded_worktree_ready_to_close(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    _add_task_worktree(repo, tmp_path)

    result = module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'ready_to_close'
    assert entry.has_active_worktree is True
    assert entry.worktree_dirty is False
    assert entry.landed_in_primary is False
    assert 'unlanded_in_primary' in entry.reason_codes


def test_audit_task_closeout_marks_multi_change_worktree_review(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    _run_git(repo, 'checkout', 'task/demo')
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
    _run_git(repo, 'add', 'openspec')
    _run_git(repo, 'commit', '-m', 'add multiple active changes')
    _run_git(repo, 'checkout', 'dev')
    _add_task_worktree(repo, tmp_path)

    result = module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'review'
    assert 'multiple_active_changes' in entry.reason_codes
    assert 'manual_scope_review_required' in entry.reason_codes


def test_audit_task_closeout_marks_high_divergence_review(
    monkeypatch,
    tmp_path: Path,
) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    _add_task_worktree(repo, tmp_path)
    monkeypatch.setattr(module, '_branch_divergence_counts', lambda *args, **kwargs: (16, 51))

    result = module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'review'
    assert 'high_unique_commit_count' in entry.reason_codes
    assert 'high_primary_drift' in entry.reason_codes
    assert 'manual_rebase_review_required' in entry.reason_codes


def test_audit_task_closeout_marks_landed_ref_only_branch_ready_to_archive(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_head = _run_git(repo, 'rev-parse', 'task/demo').stdout.strip()
    _run_git(repo, 'cherry-pick', task_head)

    result = module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'ready_to_archive_ref'
    assert entry.has_active_worktree is False
    assert entry.landed_in_primary is True


def test_audit_task_closeout_keeps_dirty_worktree_in_review(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = _add_task_worktree(repo, tmp_path)
    _run_git(repo, 'merge', '--ff-only', 'task/demo')
    (task_worktree / 'README.md').write_text('dirty\n', encoding='utf-8')

    result = module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'review'
    assert entry.worktree_dirty is True
    assert 'manual_cleanup_required' in entry.reason_codes


def test_audit_task_closeout_treats_prunable_worktree_as_ref_only(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = _add_task_worktree(repo, tmp_path)
    _run_git(repo, 'merge', '--ff-only', 'task/demo')
    shutil.rmtree(task_worktree)

    result = module.audit_task_closeout(repo)
    entry = _entry(result, 'task/demo')

    assert entry.classification == 'ready_to_archive_ref'
    assert entry.has_active_worktree is False
    assert entry.worktree_dirty is None
    assert 'prunable_worktree_metadata' in entry.reason_codes


def test_closeout_task_branch_retires_landed_clean_worktree(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = _add_task_worktree(repo, tmp_path)
    _run_git(repo, 'merge', '--ff-only', 'task/demo')
    _sync_promotion_path(repo)
    archive_root = tmp_path / 'archive'

    result = module.closeout_task_branch(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.integration_result is None
    assert result.retirement_result is not None
    assert result.archive_result is None
    assert not task_worktree.exists()
    deleted_ref = _run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_closeout_task_branch_prunes_stale_worktree_metadata_before_archiving(
    tmp_path: Path,
) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = _add_task_worktree(repo, tmp_path)
    _run_git(repo, 'merge', '--ff-only', 'task/demo')
    _sync_promotion_path(repo)
    archive_root = tmp_path / 'archive'
    shutil.rmtree(task_worktree)

    result = module.closeout_task_branch(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.integration_result is None
    assert result.retirement_result is None
    assert result.archive_result is not None
    deleted_ref = _run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_closeout_task_branch_integrates_and_retires_clean_unlanded_worktree(
    tmp_path: Path,
) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = _add_task_worktree(repo, tmp_path)
    archive_root = tmp_path / 'archive'

    result = module.closeout_task_branch(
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
    deleted_ref = _run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_closeout_task_branch_deletes_local_submit_branch(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    _run_git(repo, 'branch', 'submit/demo', 'task/demo')
    task_worktree = _add_task_worktree(repo, tmp_path)
    _run_git(repo, 'merge', '--ff-only', 'task/demo')
    _sync_promotion_path(repo)
    archive_root = tmp_path / 'archive'

    result = module.closeout_task_branch(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.integration_result is None
    assert result.retirement_result is not None
    assert not task_worktree.exists()
    deleted_submit_ref = _run_git(
        repo,
        'rev-parse',
        '--verify',
        'refs/heads/submit/demo',
        check=False,
    )
    assert deleted_submit_ref.returncode != 0


def test_closeout_task_branch_archive_landed_ref_only_branch(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_head = _run_git(repo, 'rev-parse', 'task/demo').stdout.strip()
    _run_git(repo, 'cherry-pick', task_head)
    _sync_promotion_path(repo)
    archive_root = tmp_path / 'archive'

    result = module.closeout_task_branch(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.integration_result is None
    assert result.retirement_result is None
    assert result.archive_result is not None
    deleted_ref = _run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_closeout_task_branch_rejects_current_target_worktree(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = _add_task_worktree(repo, tmp_path)
    _run_git(repo, 'merge', '--ff-only', 'task/demo')
    _sync_promotion_path(repo)

    with pytest.raises(
        RuntimeError, match='must run from the primary checkout or another linked worktree'
    ):
        module.closeout_task_branch(
            repo,
            branch_name='demo',
            current_root=task_worktree,
        )


def test_closeout_task_branch_rejects_manual_review_candidate(
    monkeypatch,
    tmp_path: Path,
) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    _add_task_worktree(repo, tmp_path)
    monkeypatch.setattr(module, '_branch_divergence_counts', lambda *args, **kwargs: (16, 51))

    with pytest.raises(RuntimeError, match='requires manual review before closeout'):
        module.closeout_task_branch(
            repo,
            branch_name='demo',
        )


def test_closeout_task_branch_rejects_primary_promotion_drift(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _run_git(repo, 'checkout', 'master')
    (repo / 'README.md').write_text('master drift\n', encoding='utf-8')
    _run_git(repo, 'commit', '-am', 'master drift')
    _run_git(repo, 'checkout', 'dev')

    with pytest.raises(
        RuntimeError, match='Primary promotion path must be aligned before export or closeout'
    ):
        module.closeout_task_branch(repo, branch_name='demo')
