"""Tests for di_effect_tooling.repo.task_branch.materialization."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.materialization as module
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
    (repo / 'alpha.txt').write_text('alpha\n', encoding='utf-8')
    (repo / 'beta.txt').write_text('beta\n', encoding='utf-8')
    (repo / 'gamma.txt').write_text('gamma\n', encoding='utf-8')
    _run_git(repo, 'add', 'alpha.txt', 'beta.txt', 'gamma.txt')
    _run_git(repo, 'commit', '-m', 'init')
    _run_git(repo, 'branch', '-M', 'dev')
    return repo


# ============================================================================
# Tests
# ============================================================================


def test_materialize_slice_branch_creates_local_integration_branch_without_touching_real_index(
    tmp_path: Path,
) -> None:
    repo = _init_repo(tmp_path)
    (repo / 'alpha.txt').write_text('alpha changed\n', encoding='utf-8')
    (repo / 'beta.txt').write_text('beta changed\n', encoding='utf-8')
    pathspec_file = repo / 'slice_paths.txt'
    pathspec_file.write_text('alpha.txt\n', encoding='utf-8')

    result = module.materialize_slice_branch(
        repo,
        branch_name='kernel-convergence-slice-alpha',
        pathspec_file=pathspec_file,
        message='materialize alpha slice',
        body_lines=('Body line',),
    )

    assert result.branch_name == 'integration/kernel-convergence-slice-alpha'
    assert (
        _run_git(repo, 'rev-parse', '--verify', result.branch_name).stdout.strip()
        == result.commit_sha
    )
    assert _run_git(repo, 'diff', '--cached', '--name-only').stdout.strip() == ''
    assert sorted(_run_git(repo, 'diff', '--name-only').stdout.strip().splitlines()) == [
        'alpha.txt',
        'beta.txt',
    ]
    assert (
        _run_git(repo, 'diff', '--name-only', 'HEAD', result.branch_name).stdout.strip()
        == 'alpha.txt'
    )
    commit_text = _run_git(repo, 'show', '--format=%B', '--no-patch', result.commit_sha).stdout
    assert 'materialize alpha slice' in commit_text
    assert 'Body line' in commit_text


def test_materialize_slice_branch_supports_deleted_paths(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    (repo / 'gamma.txt').unlink()
    pathspec_file = repo / 'slice_paths.txt'
    pathspec_file.write_text('gamma.txt\n', encoding='utf-8')

    result = module.materialize_slice_branch(
        repo,
        branch_name='integration/kernel-convergence-slice-delete',
        pathspec_file=pathspec_file,
        message='materialize delete slice',
    )

    diff_lines = (
        _run_git(repo, 'diff', '--name-status', 'HEAD', result.branch_name)
        .stdout.strip()
        .splitlines()
    )
    assert diff_lines == ['D\tgamma.txt']
    assert _run_git(repo, 'diff', '--cached', '--name-only').stdout.strip() == ''


def test_materialize_slice_branch_supports_tracked_ignored_generated_files(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    generated_dir = repo / 'docs' / '_generated'
    generated_dir.mkdir(parents=True, exist_ok=True)
    generated_file = generated_dir / 'artifact.md'
    generated_file.write_text('artifact v1\n', encoding='utf-8')
    (repo / '.gitignore').write_text('docs/_generated/\n', encoding='utf-8')
    _run_git(repo, 'add', '.gitignore')
    _run_git(repo, 'add', '-f', 'docs/_generated/artifact.md')
    _run_git(repo, 'commit', '-m', 'track ignored generated artifact')

    generated_file.write_text('artifact v2\n', encoding='utf-8')
    pathspec_file = repo / 'slice_paths.txt'
    pathspec_file.write_text('docs/_generated/artifact.md\n', encoding='utf-8')

    result = module.materialize_slice_branch(
        repo,
        branch_name='integration/kernel-convergence-slice-doc-generated',
        pathspec_file=pathspec_file,
        message='materialize generated doc slice',
    )

    assert (
        _run_git(repo, 'diff', '--name-only', 'HEAD', result.branch_name).stdout.strip()
        == 'docs/_generated/artifact.md'
    )
    assert _run_git(repo, 'diff', '--cached', '--name-only').stdout.strip() == ''


def test_materialize_slice_branch_rejects_empty_slice(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    pathspec_file = repo / 'slice_paths.txt'
    pathspec_file.write_text('alpha.txt\n', encoding='utf-8')

    with pytest.raises(RuntimeError, match='produced no changes'):
        module.materialize_slice_branch(
            repo,
            branch_name='integration/kernel-convergence-empty',
            pathspec_file=pathspec_file,
            message='materialize empty slice',
        )


def test_materialize_slice_branch_rejects_non_integration_branch_name(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    (repo / 'alpha.txt').write_text('alpha changed\n', encoding='utf-8')
    pathspec_file = repo / 'slice_paths.txt'
    pathspec_file.write_text('alpha.txt\n', encoding='utf-8')

    with pytest.raises(ValueError, match='integration/\\*'):
        module.materialize_slice_branch(
            repo,
            branch_name='submit/kernel-convergence-slice-alpha',
            pathspec_file=pathspec_file,
            message='materialize alpha slice',
        )
