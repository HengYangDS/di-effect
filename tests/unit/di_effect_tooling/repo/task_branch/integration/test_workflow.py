"""Tests for di_effect_tooling.repo.task_branch.integration.workflow."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_branch.integration.workflow as module
from di_effect_tooling.repo.task_worktree.integration.control import (
    IntegrationWorktreeBootstrapResult,
)
from tests._namespace import command_result
from tests.unit.di_effect_tooling.repo.task_worktree._support import primary_status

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
    assert command[:2] == ['git', '-c']
    assert command[2].startswith('core.hooksPath=')
    assert command[3:] == list(expected_git_args)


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

    with patch.object(module, 'ensure_integration_worktree', return_value=bootstrap), patch.object(
        module,
        'git_ref_exists',
        side_effect=_fake_ref_exists,
    ), patch.object(
        module,
        'git_is_dirty',
        return_value=False,
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(commands),
    ) as run_command, patch.object(
        module,
        'evaluate_primary_worktree_branch',
        return_value=primary_status(primary, primary),
    ), patch.object(
        module,
        'BRANCH_PROMOTION_RELEASE_BRANCHES',
        ('master',),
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
    assert run_command.call_args_list[1].args[0] == ['git', 'reset', '--hard', 'origin/dev']
    assert run_command.call_args_list[5].args[0] == ['git', 'cherry', 'origin/dev', 'task/demo']
    _assert_hook_isolated_command(
        run_command.call_args_list[6].args[0],
        'cherry-pick',
        'c1',
        'c2',
    )
    _assert_hook_isolated_command(
        run_command.call_args_list[7].args[0],
        'merge',
        '--ff-only',
        'integration/dev',
    )
    assert run_command.call_args_list[8].args[0] == [
        'git',
        'merge-base',
        '--is-ancestor',
        'master',
        'dev',
    ]
    assert run_command.call_args_list[9].args[0] == ['git', 'branch', '-f', 'master', 'dev']
    assert run_command.call_args_list[10].args[0] == ['git', 'push', 'origin', 'dev', 'master']


def test_integrate_task_branch_aligns_existing_submit_branch(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)
    commands = iter(
        [
            _completed(stdout='https://example.test/repo.git\n'),
            _completed(),
            _completed(stdout='base123\n'),
            _completed(stdout=''),
            _completed(stdout='c1\n'),
            _completed(),
            _completed(),
            _completed(),
            _completed(),
            _completed(stdout='submitsha\n'),
            _completed(),
            _completed(),
        ]
    )

    def _fake_ref_exists(_root: Path, ref: str) -> bool:
        return ref in {'refs/heads/task/demo', 'refs/heads/submit/demo'}

    with patch.object(module, 'ensure_integration_worktree', return_value=bootstrap), patch.object(
        module,
        'git_ref_exists',
        side_effect=_fake_ref_exists,
    ), patch.object(
        module,
        'git_is_dirty',
        return_value=False,
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(commands),
    ) as run_command, patch.object(
        module,
        'evaluate_primary_worktree_branch',
        return_value=_status(primary),
    ):
        result = module.integrate_task_branch(
            primary,
            source_branch='demo',
            current_root=primary,
            push=True,
        )

    assert result.pushed_refs == ('dev', 'submit/demo')
    assert run_command.call_args_list[8].args[0] == ['git', 'branch', '-f', 'submit/demo', 'dev']
    assert run_command.call_args_list[9].args[0] == ['git', 'rev-parse', 'submit/demo']
    assert run_command.call_args_list[10].args[0] == ['git', 'push', 'origin', 'dev', 'submit/demo']


def test_integrate_task_branch_rejects_dirty_integration_worktree(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    integration_root = tmp_path / 'di-effect-integration-dev'
    bootstrap = _bootstrap(primary, integration_root)

    with patch.object(module, 'ensure_integration_worktree', return_value=bootstrap), patch.object(
        module,
        'git_ref_exists',
        return_value=True,
    ), patch.object(
        module,
        'git_is_dirty',
        side_effect=[False, True],
    ), pytest.raises(RuntimeError, match='Dedicated integration worktree must be clean'):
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

    with patch.object(module, 'ensure_integration_worktree', return_value=bootstrap), patch.object(
        module,
        'git_ref_exists',
        return_value=True,
    ), patch.object(
        module,
        'git_is_dirty',
        return_value=False,
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(commands),
    ), pytest.raises(RuntimeError, match='merge commits'):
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

    with patch.object(module, 'ensure_integration_worktree', return_value=bootstrap), patch.object(
        module,
        'git_ref_exists',
        return_value=True,
    ), patch.object(
        module,
        'git_is_dirty',
        return_value=False,
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(commands),
    ) as run_command, patch.object(
        module,
        'evaluate_primary_worktree_branch',
        return_value=primary_status(primary, primary),
    ), patch.object(
        module,
        'primary_integration_branch',
        return_value='dev',
    ):
        result = module.export_submit_branch(
            primary,
            source_branch='demo',
            current_root=primary,
            expected_primary_branch='',
        )

    assert result.replayed_commits == ()
    assert result.submit_branch == 'submit/demo'
    assert result.pushed_refs == ()
    commands = [call.args[0] for call in run_command.call_args_list]
    assert commands[:3] == [
        ['git', 'rev-parse', 'dev'],
        ['git', 'rev-parse', 'master'],
        ['git', 'rev-parse', 'integration/dev'],
    ]
    assert commands[3:7] == [
        ['git', 'reset', '--hard', 'origin/dev'],
        ['git', 'merge-base', 'origin/dev', 'task/demo'],
        ['git', 'rev-list', '--merges', 'base123..task/demo'],
        ['git', 'rev-list', '--reverse', 'base123..task/demo'],
    ]
    assert commands[7] == ['git', 'branch', '-f', 'submit/demo', 'dev']
    assert commands[8] == ['git', 'rev-parse', 'submit/demo']
    assert commands[9] == ['git', 'reset', '--hard', 'dev']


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

    with patch.object(module, 'ensure_integration_worktree', return_value=bootstrap), patch.object(
        module,
        'git_ref_exists',
        return_value=True,
    ), patch.object(
        module,
        'git_is_dirty',
        return_value=False,
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(commands),
    ) as run_command, patch.object(
        module,
        'evaluate_primary_worktree_branch',
        return_value=primary_status(primary, primary),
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
    commands_seen = [call.args[0] for call in run_command.call_args_list]
    assert commands_seen[0] == ['git', 'remote', 'get-url', 'origin']
    assert commands_seen[1:4] == [
        ['git', 'rev-parse', 'dev'],
        ['git', 'rev-parse', 'master'],
        ['git', 'rev-parse', 'integration/dev'],
    ]
    assert commands_seen[4:9] == [
        ['git', 'reset', '--hard', 'origin/dev'],
        ['git', 'merge-base', 'origin/dev', 'task/demo'],
        ['git', 'rev-list', '--merges', 'base123..task/demo'],
        ['git', 'rev-list', '--reverse', 'base123..task/demo'],
        ['git', 'cherry', 'origin/dev', 'task/demo'],
    ]
    _assert_hook_isolated_command(commands_seen[9], 'cherry-pick', 'c1', 'c2')
    assert commands_seen[10] == ['git', 'branch', '-f', 'submit/demo', 'dev']
    assert commands_seen[11] == ['git', 'rev-parse', 'submit/demo']
    assert commands_seen[12] == ['git', 'reset', '--hard', 'dev']
    assert commands_seen[13] == [
        'git',
        'push',
        '--force-with-lease',
        'origin',
        'refs/heads/submit/demo:refs/heads/submit/demo',
    ]
    assert not any(command[1:3] == ['merge', '--ff-only'] for command in commands_seen[4:])


def test_export_submit_branch_rejects_primary_promotion_drift(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'

    with patch.object(
        module,
        'assert_primary_promotion_path_aligned',
        side_effect=RuntimeError(
            'Primary promotion path must be aligned before export or closeout'
        ),
    ), pytest.raises(RuntimeError, match='Primary promotion path must be aligned'):
        module.export_submit_branch(primary, source_branch='demo')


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

    with patch.object(module, 'ensure_integration_worktree', return_value=bootstrap), patch.object(
        module,
        'git_ref_exists',
        return_value=True,
    ), patch.object(
        module,
        'git_is_dirty',
        return_value=False,
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(commands),
    ) as run_command, patch.object(
        module,
        'evaluate_primary_worktree_branch',
        return_value=primary_status(primary, primary),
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
    commands_seen = [call.args[0] for call in run_command.call_args_list]
    assert commands_seen[-3] == ['git', 'branch', '-f', 'submit/demo-local', 'dev']
    assert commands_seen[-2] == ['git', 'rev-parse', 'submit/demo-local']
    assert commands_seen[-1] == ['git', 'reset', '--hard', 'dev']
