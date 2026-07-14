"""Tests for di_effect_tooling.repo.branch_promotion.remote_audit."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path

import di_effect_tooling.repo.branch_promotion.remote_audit as module
from di_effect_tooling.process.commands.execution.run import run_command

# ============================================================================
# Private Helpers
# ============================================================================


def _run_git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return run_command(
        ['git', *args],
        cwd=root,
        check=check,
        capture_output=True,
        text=True,
    )


def _init_repo(tmp_path: Path) -> Path:
    repo = tmp_path / 'di-effect'
    repo.mkdir(parents=True, exist_ok=True)
    _run_git(repo, 'init')
    _run_git(repo, 'config', 'user.email', 'test@example.com')
    _run_git(repo, 'config', 'user.name', 'Test User')
    _run_git(repo, 'config', 'commit.gpgsign', 'false')
    (repo / 'README.md').write_text('base\n', encoding='utf-8')
    _run_git(repo, 'add', 'README.md')
    _run_git(repo, 'commit', '-m', 'init')
    _run_git(repo, 'branch', '-M', 'dev')
    return repo


def _set_remote_ref(repo: Path, ref: str) -> None:
    head = _run_git(repo, 'rev-parse', 'HEAD').stdout.strip()
    _run_git(repo, 'update-ref', ref, head)


def _entry(result: module.ForbiddenRemoteBranchAuditResult, branch_name: str) -> object:
    return next(item for item in result.entries if item.branch_name == branch_name)


# ============================================================================
# Tests
# ============================================================================


def test_audit_forbidden_remote_branches_reports_task_and_integration_refs(
    tmp_path: Path,
) -> None:
    repo = _init_repo(tmp_path)
    _set_remote_ref(repo, 'refs/remotes/origin/dev')
    _set_remote_ref(repo, 'refs/remotes/origin/task/demo')
    _set_remote_ref(repo, 'refs/remotes/origin/integration/demo')
    _set_remote_ref(repo, 'refs/remotes/origin/submit/demo')
    _run_git(repo, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/dev')

    result = module.audit_forbidden_remote_branches(repo)

    assert result.remote_name is None
    assert result.scanned_remote_names == ('origin',)
    assert result.scanned_remote_ref_count == 5
    assert tuple(item.branch_name for item in result.entries) == (
        'integration/demo',
        'task/demo',
    )
    task_entry = _entry(result, 'task/demo')
    assert task_entry.branch_role == 'task'
    assert task_entry.recommended_delete_command == 'git push origin --delete task/demo'
    assert any('Remote task branch publication is blocked' in item for item in task_entry.issues)
    integration_entry = _entry(result, 'integration/demo')
    assert integration_entry.branch_role == 'integration'
    assert integration_entry.recommended_delete_command == (
        'git push origin --delete integration/demo'
    )
    assert any(
        'Remote integration branch publication is blocked' in item
        for item in integration_entry.issues
    )


def test_audit_forbidden_remote_branches_filters_one_remote(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _set_remote_ref(repo, 'refs/remotes/origin/task/demo')
    _set_remote_ref(repo, 'refs/remotes/upstream/task/other')

    result = module.audit_forbidden_remote_branches(
        repo,
        remote_name=' origin ',
    )

    assert result.remote_name == 'origin'
    assert result.scanned_remote_names == ('origin',)
    assert result.scanned_remote_ref_count == 1
    assert tuple(item.branch_name for item in result.entries) == ('task/demo',)


def test_audit_forbidden_remote_branches_returns_empty_when_no_forbidden_refs(
    tmp_path: Path,
) -> None:
    repo = _init_repo(tmp_path)
    _set_remote_ref(repo, 'refs/remotes/origin/dev')
    _set_remote_ref(repo, 'refs/remotes/origin/master')
    _set_remote_ref(repo, 'refs/remotes/origin/submit/demo')
    _run_git(repo, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/dev')

    result = module.audit_forbidden_remote_branches(repo)

    assert result.scanned_remote_names == ('origin',)
    assert result.scanned_remote_ref_count == 4
    assert result.entries == ()
