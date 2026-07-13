"""Tests for di_effect_tooling.repo.task_branch.integration.workflow."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_branch.integration.workflow as module
from di_effect_tooling.repo.task_worktree.integration.control import (
    IntegrationWorktreeBootstrapResult,
)
from tests._namespace import command_result
from tests._task_worktree_fixtures import primary_status

# ============================================================================
# Private Helpers
# ============================================================================


def _prepare_checkout_pair(primary_root: Path, integration_root: Path) -> None:
    primary_root.mkdir(parents=True, exist_ok=True)
    (primary_root / '.git').mkdir(parents=True, exist_ok=True)
    integration_root.mkdir(parents=True, exist_ok=True)
    integration_git_dir = primary_root / '.git' / 'worktrees' / integration_root.name
    integration_git_dir.mkdir(parents=True, exist_ok=True)
    (integration_root / '.git').write_text(
        f'gitdir: {integration_git_dir.as_posix()}\n',
        encoding='utf-8',
    )


def _bootstrap(primary_root: Path, integration_root: Path) -> IntegrationWorktreeBootstrapResult:
    _prepare_checkout_pair(primary_root, integration_root)
    status = primary_status(primary_root, primary_root)
    return IntegrationWorktreeBootstrapResult(
        integration_branch='dev',
        worktree_branch='integration/dev',
        worktree_path=integration_root.resolve(),
        created=True,
        reused_existing=False,
        primary_status=status,
    )


def _assert_hook_isolated_command(command: Sequence[str], *expected_git_args: str) -> None:
    assert command[:4] == ['git', '-c', 'commit.gpgsign=false', '-c']
    assert command[4].startswith('core.hooksPath=')
    assert command[5:] == list(expected_git_args)


def _run_command_calls(mock: object) -> Sequence[Sequence[str]]:
    return [call[0][0] for call in mock.call_args_list]


def _run_command_call(mock: object, index: int) -> Sequence[str]:
    return _run_command_calls(mock)[index]


# ============================================================================
# Tests
# ============================================================================


def test_integrate_task_branch_replays_commits_promotes_release_and_pushes(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)
    commands = iter(
        [
            command_result(stdout='https://example.test/repo.git\n'),
            command_result(),
            command_result(stdout='base123\n'),
            command_result(stdout=''),
            command_result(stdout='c1\nc2\n'),
            command_result(stdout=''),
            command_result(),
            command_result(),
            command_result(returncode=0),
            command_result(),
            command_result(),
        ]
    )

    def _fake_ref_exists(_root: Path, ref: str) -> bool:
        return ref in {'refs/heads/task/demo', 'refs/heads/master'}

    with (
        patch.object(module, 'ensure_integration_worktree', return_value=bootstrap),
        patch.object(
            module,
            'git_ref_exists',
            side_effect=_fake_ref_exists,
        ),
        patch.object(
            module,
            'git_is_dirty',
            return_value=False,
        ),
        patch.object(
            module,
            'resolve_authoritative_integration_ref',
            return_value='origin/dev',
        ),
        patch.object(
            module,
            'run_command',
            side_effect=lambda *args, **kwargs: next(commands),
        ) as run_command,
        patch.object(
            module,
            'evaluate_primary_worktree_branch',
            return_value=primary_status(primary, primary),
        ),
        patch.object(
            module,
            'BRANCH_PROMOTION_RELEASE_BRANCHES',
            ('master',),
        ),
    ):
        result = module.integrate_task_branch(
            primary,
            source_branch='demo',
            current_root=primary,
            promote_release=True,
            push=True,
        )

    assert result.source_branch == 'task/demo'
    assert result.replayed_commits == ('c1', 'c2')
    assert result.promoted_release_branch == 'master'
    assert result.pushed_refs == ('dev', 'master')
    assert _run_command_call(run_command, 1) == ['git', 'reset', '--hard', 'origin/dev']
    assert _run_command_call(run_command, 5) == ['git', 'cherry', 'origin/dev', 'task/demo']
    _assert_hook_isolated_command(
        _run_command_call(run_command, 6),
        'cherry-pick',
        'c1',
        'c2',
    )
    _assert_hook_isolated_command(
        _run_command_call(run_command, 7),
        'merge',
        '--ff-only',
        'integration/dev',
    )
    assert _run_command_call(run_command, 8) == [
        'git',
        'merge-base',
        '--is-ancestor',
        'master',
        'dev',
    ]
    assert _run_command_call(run_command, 9) == ['git', 'branch', '-f', 'master', 'dev']
    assert _run_command_call(run_command, 10) == ['git', 'push', 'origin', 'dev', 'master']


def test_integrate_task_branch_rejects_dirty_integration_worktree(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)

    with (
        patch.object(module, 'ensure_integration_worktree', return_value=bootstrap),
        patch.object(
            module,
            'git_ref_exists',
            return_value=True,
        ),
        patch.object(
            module,
            'git_is_dirty',
            side_effect=[False, True],
        ),
        pytest.raises(RuntimeError, match='Dedicated integration worktree must be clean'),
    ):
        module.integrate_task_branch(primary, source_branch='demo', current_root=primary)


def test_integrate_task_branch_rejects_merge_commits_in_source_range(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)
    commands = iter(
        [
            command_result(),
            command_result(stdout='base123\n'),
            command_result(stdout='merge123\n'),
        ]
    )

    with (
        patch.object(module, 'ensure_integration_worktree', return_value=bootstrap),
        patch.object(
            module,
            'git_ref_exists',
            return_value=True,
        ),
        patch.object(
            module,
            'git_is_dirty',
            return_value=False,
        ),
        patch.object(
            module,
            'resolve_authoritative_integration_ref',
            return_value='origin/dev',
        ),
        patch.object(
            module,
            'run_command',
            side_effect=lambda *args, **kwargs: next(commands),
        ),
        pytest.raises(RuntimeError, match='merge commits'),
    ):
        module.integrate_task_branch(primary, source_branch='demo', current_root=primary)


def test_integrate_task_branch_skips_optional_steps_for_empty_commit_range(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)
    commands = iter(
        [
            command_result(),
            command_result(stdout='base123\n'),
            command_result(stdout=''),
            command_result(stdout=''),
            command_result(),
        ]
    )

    with (
        patch.object(module, 'ensure_integration_worktree', return_value=bootstrap),
        patch.object(
            module,
            'git_ref_exists',
            return_value=True,
        ),
        patch.object(
            module,
            'git_is_dirty',
            return_value=False,
        ),
        patch.object(
            module,
            'resolve_authoritative_integration_ref',
            return_value='origin/dev',
        ),
        patch.object(
            module,
            'run_command',
            side_effect=lambda *args, **kwargs: next(commands),
        ) as run_command,
        patch.object(
            module,
            'evaluate_primary_worktree_branch',
            return_value=primary_status(primary, primary),
        ),
        patch.object(
            module,
            'primary_integration_branch',
            return_value='dev',
        ),
    ):
        result = module.integrate_task_branch(
            primary,
            source_branch='demo',
            current_root=primary,
            expected_primary_branch='',
        )

    assert result.replayed_commits == ()
    assert result.promoted_release_branch is None
    assert result.pushed_refs == ()
    commands = _run_command_calls(run_command)
    assert commands[:4] == [
        ['git', 'reset', '--hard', 'origin/dev'],
        ['git', 'merge-base', 'origin/dev', 'task/demo'],
        ['git', 'rev-list', '--merges', 'base123..task/demo'],
        ['git', 'rev-list', '--reverse', 'base123..task/demo'],
    ]
    _assert_hook_isolated_command(commands[4], 'merge', '--ff-only', 'integration/dev')


def test_integrate_task_branch_commits_replayed_archive_dir_normalization(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)
    archive_dir = integration_root / 'openspec' / 'changes' / 'archive' / '2026-06-08-demo-20260608'
    archive_dir.mkdir(parents=True)
    (archive_dir / 'tasks.md').write_text('# Tasks\n', encoding='utf-8')
    commands = iter(
        [
            command_result(),
            command_result(stdout='base123\n'),
            command_result(stdout=''),
            command_result(stdout='c1\n'),
            command_result(stdout=''),
            command_result(),
            command_result(),
            command_result(),
            command_result(),
        ]
    )

    with (
        patch.object(module, 'ensure_integration_worktree', return_value=bootstrap),
        patch.object(
            module,
            'git_ref_exists',
            return_value=True,
        ),
        patch.object(
            module,
            'git_is_dirty',
            return_value=False,
        ),
        patch.object(
            module,
            'resolve_authoritative_integration_ref',
            return_value='origin/dev',
        ),
        patch.object(
            module,
            'run_command',
            side_effect=lambda *args, **kwargs: next(commands),
        ) as run_command,
        patch.object(
            module,
            'evaluate_primary_worktree_branch',
            return_value=primary_status(primary, primary),
        ),
    ):
        result = module.integrate_task_branch(
            primary,
            source_branch='demo',
            current_root=primary,
        )

    assert result.replayed_commits == ('c1',)
    assert not archive_dir.exists()
    assert (integration_root / 'openspec' / 'changes' / 'archive' / '2026-06-08-demo').is_dir()
    commands_seen = _run_command_calls(run_command)
    _assert_hook_isolated_command(commands_seen[5], 'cherry-pick', 'c1')
    _assert_hook_isolated_command(commands_seen[6], 'add', '--', 'openspec/changes/archive')
    _assert_hook_isolated_command(
        commands_seen[7],
        'commit',
        '--no-verify',
        '-m',
        'fix(openspec): normalize replayed archive date suffixes',
    )
    _assert_hook_isolated_command(commands_seen[8], 'merge', '--ff-only', 'integration/dev')


def test_normalize_submit_branch_name_defaults_from_task_branch() -> None:
    assert module.normalize_submit_branch_name('', source_branch='task/demo') == 'submit/demo'


def test_normalize_submit_branch_name_rejects_task_and_integration_names() -> None:
    with pytest.raises(ValueError, match='task/\\* or integration/\\*'):
        module.normalize_submit_branch_name('task/demo')

    with pytest.raises(ValueError, match='task/\\* or integration/\\*'):
        module.normalize_submit_branch_name('integration/dev')


def test_export_submit_branch_replays_commits_materializes_branch_and_pushes(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)
    commands = iter(
        [
            command_result(stdout='https://example.test/repo.git\n'),
            command_result(),
            command_result(stdout='base123\n'),
            command_result(stdout=''),
            command_result(stdout='c1\nc2\n'),
            command_result(stdout=''),
            command_result(),
            command_result(),
            command_result(stdout='submitsha\n'),
            command_result(),
        ]
    )

    with (
        patch.object(module, 'ensure_integration_worktree', return_value=bootstrap),
        patch.object(
            module,
            'git_ref_exists',
            return_value=True,
        ),
        patch.object(
            module,
            'git_is_dirty',
            return_value=False,
        ),
        patch.object(
            module,
            'resolve_authoritative_integration_ref',
            return_value='origin/dev',
        ),
        patch.object(
            module,
            'run_command',
            side_effect=lambda *args, **kwargs: next(commands),
        ) as run_command,
        patch.object(
            module,
            'evaluate_primary_worktree_branch',
            return_value=primary_status(primary, primary),
        ),
    ):
        result = module.export_submit_branch(
            primary,
            source_branch='demo',
            current_root=primary,
            push=True,
        )

    assert result.source_branch == 'task/demo'
    assert result.submit_branch == 'submit/demo'
    assert result.remote_submit_branch == 'submit/demo'
    assert result.replayed_commits == ('c1', 'c2')
    assert result.exported_commit == 'submitsha'
    assert result.pushed_refs == ('submit/demo',)
    commands_seen = _run_command_calls(run_command)
    assert commands_seen[1:5] == [
        ['git', 'reset', '--hard', 'origin/dev'],
        ['git', 'merge-base', 'origin/dev', 'task/demo'],
        ['git', 'rev-list', '--merges', 'base123..task/demo'],
        ['git', 'rev-list', '--reverse', 'base123..task/demo'],
    ]
    assert commands_seen[5] == ['git', 'cherry', 'origin/dev', 'task/demo']
    _assert_hook_isolated_command(commands_seen[6], 'cherry-pick', 'c1', 'c2')
    assert commands_seen[7] == ['git', 'branch', '-f', 'submit/demo', 'integration/dev']
    assert commands_seen[8] == ['git', 'rev-parse', 'submit/demo']
    assert commands_seen[9] == [
        'git',
        'push',
        '--force-with-lease',
        'origin',
        'refs/heads/submit/demo:refs/heads/submit/demo',
    ]
    assert not any(command[1:3] == ['merge', '--ff-only'] for command in commands_seen[1:])


def test_export_submit_branch_uses_custom_remote_submit_branch(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)
    commands = iter(
        [
            command_result(),
            command_result(stdout='base123\n'),
            command_result(stdout=''),
            command_result(stdout=''),
            command_result(),
            command_result(stdout='submitsha\n'),
        ]
    )

    with (
        patch.object(module, 'ensure_integration_worktree', return_value=bootstrap),
        patch.object(
            module,
            'git_ref_exists',
            return_value=True,
        ),
        patch.object(
            module,
            'git_is_dirty',
            return_value=False,
        ),
        patch.object(
            module,
            'resolve_authoritative_integration_ref',
            return_value='origin/dev',
        ),
        patch.object(
            module,
            'run_command',
            side_effect=lambda *args, **kwargs: next(commands),
        ),
        patch.object(
            module,
            'evaluate_primary_worktree_branch',
            return_value=primary_status(primary, primary),
        ),
    ):
        result = module.export_submit_branch(
            primary,
            source_branch='demo',
            submit_branch='submit/demo-local',
            remote_submit_branch='submit/demo-review',
            current_root=primary,
            push=False,
        )

    assert result.submit_branch == 'submit/demo-local'
    assert result.remote_submit_branch == 'submit/demo-review'
    assert result.pushed_refs == ()
