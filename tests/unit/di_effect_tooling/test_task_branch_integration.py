"""Tests for di_effect_tooling.repo.task_branch_integration."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Sequence
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_branch_integration as module
from di_effect_tooling.repo.integration_worktree import IntegrationWorktreeBootstrapResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo

# ============================================================================
# Helpers
# ============================================================================


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> SimpleNamespace:
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def _status(primary_root: Path) -> PrimaryWorktreeStatus:
    return PrimaryWorktreeStatus(
        current_root=primary_root,
        expected_branch='dev',
        primary_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=False,
        primary_matches_expected=True,
    )


def _prepare_checkout_pair(primary_root: Path, integration_root: Path) -> None:
    primary_root.mkdir(parents=True, exist_ok=True)
    (primary_root / '.git').mkdir(parents=True, exist_ok=True)
    integration_root.mkdir(parents=True, exist_ok=True)
    integration_git_dir = primary_root / '.git' / 'worktrees' / integration_root.name
    integration_git_dir.mkdir(parents=True, exist_ok=True)
    (integration_root / '.git').write_text(
        'gitdir: {0}\n'.format(integration_git_dir.as_posix()),
        encoding='utf-8',
    )


def _bootstrap(primary_root: Path, integration_root: Path) -> IntegrationWorktreeBootstrapResult:
    _prepare_checkout_pair(primary_root, integration_root)
    status = _status(primary_root)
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
            _completed(stdout='https://example.test/repo.git\n'),
            _completed(),
            _completed(stdout='base123\n'),
            _completed(stdout=''),
            _completed(stdout='c1\nc2\n'),
            _completed(stdout=''),
            _completed(),
            _completed(),
            _completed(returncode=0),
            _completed(),
            _completed(),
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
        return_value=_status(primary),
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
            _completed(),
            _completed(stdout='base123\n'),
            _completed(stdout='merge123\n'),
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
            _completed(stdout='abc123\n'),
            _completed(stdout='abc123\n'),
            _completed(stdout='abc123\n'),
            _completed(),
            _completed(stdout='base123\n'),
            _completed(stdout=''),
            _completed(stdout=''),
            _completed(),
            _completed(stdout='submitsha\n'),
            _completed(),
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
        return_value=_status(primary),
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


def test_assert_push_remote_exists_raises_when_remote_missing(tmp_path: Path) -> None:
    with patch.object(
        module,
        '_run_git',
        return_value=_completed(returncode=1, stderr='missing remote'),
    ), pytest.raises(RuntimeError, match='remote origin is unavailable'):
        module._assert_push_remote_exists(tmp_path, remote_name='origin')  # noqa: SLF001


def test_assert_clean_checkout_raises_when_state_unknown(tmp_path: Path) -> None:
    with patch.object(module, 'git_is_dirty', return_value=None), pytest.raises(
        RuntimeError,
        match='Unable to determine whether Primary checkout is dirty',
    ):
        module._assert_clean_checkout(tmp_path, label='Primary checkout')  # noqa: SLF001


def test_reset_integration_worktree_raises_on_git_failure(tmp_path: Path) -> None:
    with patch.object(
        module,
        '_run_git',
        return_value=_completed(returncode=1, stderr='reset failed'),
    ), pytest.raises(RuntimeError, match='Failed to reset the dedicated integration worktree'):
        module._reset_integration_worktree(tmp_path, authoritative_ref='origin/dev')  # noqa: SLF001


def test_merge_base_raises_when_git_returns_empty_stdout(tmp_path: Path) -> None:
    with patch.object(
        module,
        '_run_git',
        return_value=_completed(stdout=''),
    ), pytest.raises(RuntimeError, match='empty ref'):
        module._merge_base(  # noqa: SLF001
            tmp_path,
            authoritative_ref='origin/dev',
            source_branch='task/demo',
        )


def test_source_replay_commits_raises_when_reverse_listing_fails(tmp_path: Path) -> None:
    commands = iter(
        [
            _completed(stdout=''),
            _completed(returncode=1, stderr='rev-list failed'),
        ]
    )

    with patch.object(
        module,
        '_run_git',
        side_effect=lambda *args, **kwargs: next(commands),
    ), pytest.raises(RuntimeError, match='Failed to list replay commits'):
        module._source_replay_commits(  # noqa: SLF001
            tmp_path,
            base_ref='base123',
            primary_ref='origin/dev',
            head_ref='task/demo',
        )


def test_source_replay_commits_skips_patch_equivalent_commits(tmp_path: Path) -> None:
    commands = iter(
        [
            _completed(stdout=''),
            _completed(stdout='c1\nc2\n'),
            _completed(stdout='- c1\n+ c2\n'),
        ]
    )

    with patch.object(
        module,
        '_run_git',
        side_effect=lambda *args, **kwargs: next(commands),
    ) as run_git:
        result = module._source_replay_commits(  # noqa: SLF001
            tmp_path,
            base_ref='base123',
            primary_ref='origin/dev',
            head_ref='task/demo',
        )

    assert result == ('c2',)
    assert run_git.call_args_list[2].args[1] == ['cherry', 'origin/dev', 'task/demo']


def test_source_replay_commits_raises_when_cherry_inspection_fails(tmp_path: Path) -> None:
    commands = iter(
        [
            _completed(stdout=''),
            _completed(stdout='c1\n'),
            _completed(returncode=1, stderr='cherry failed'),
        ]
    )

    with patch.object(
        module,
        '_run_git',
        side_effect=lambda *args, **kwargs: next(commands),
    ), pytest.raises(RuntimeError, match='Failed to inspect patch-equivalent commits'):
        module._source_replay_commits(  # noqa: SLF001
            tmp_path,
            base_ref='base123',
            primary_ref='origin/dev',
            head_ref='task/demo',
        )


def test_cherry_pick_commits_aborts_and_raises_on_failure(tmp_path: Path) -> None:
    commands = iter(
        [
            _completed(returncode=1, stderr='conflict'),
            _completed(),
        ]
    )

    with patch.object(
        module,
        '_run_git',
        side_effect=lambda *args, **kwargs: next(commands),
    ) as run_git, pytest.raises(RuntimeError, match='Failed to replay task commits'):
        module._cherry_pick_commits(tmp_path, ('c1', 'c2'))  # noqa: SLF001

    assert run_git.call_args_list[1].args[1] == ['cherry-pick', '--abort']


def test_promote_release_branch_rejects_missing_release_branch(tmp_path: Path) -> None:
    with patch.object(
        module,
        'BRANCH_PROMOTION_RELEASE_BRANCHES',
        ('master',),
    ), patch.object(
        module,
        'git_ref_exists',
        return_value=False,
    ), pytest.raises(RuntimeError, match='Release branch is missing locally'):
        module._promote_release_branch(tmp_path, integration_branch='dev')  # noqa: SLF001


def test_promote_release_branch_rejects_non_ancestor_release(tmp_path: Path) -> None:
    with patch.object(
        module,
        'BRANCH_PROMOTION_RELEASE_BRANCHES',
        ('master',),
    ), patch.object(
        module,
        'git_ref_exists',
        return_value=True,
    ), patch.object(
        module,
        '_is_ancestor',
        return_value=False,
    ), pytest.raises(RuntimeError, match='fast-forward blocked'):
        module._promote_release_branch(tmp_path, integration_branch='dev')  # noqa: SLF001


def test_push_updated_refs_deduplicates_before_push(tmp_path: Path) -> None:
    with patch.object(module, '_run_git', return_value=_completed()) as run_git:
        module._push_updated_refs(  # noqa: SLF001
            tmp_path,
            remote_name='origin',
            refs=('dev', 'master', 'dev', ''),
        )

    assert run_git.call_args.args[1] == ['push', 'origin', 'dev', 'master']


def test_release_branch_name_rejects_blank_policy_token() -> None:
    with patch.object(
        module,
        'BRANCH_PROMOTION_RELEASE_BRANCHES',
        ('blank',),
    ), patch.object(
        module,
        'normalize_branch_name',
        return_value='   ',
    ), pytest.raises(RuntimeError, match='resolved to empty'):
        module._release_branch_name()  # noqa: SLF001


def test_is_ancestor_handles_false_and_errors(tmp_path: Path) -> None:
    with patch.object(module, '_run_git', return_value=_completed(returncode=1)):
        assert module._is_ancestor(tmp_path, older='master', newer='dev') is False  # noqa: SLF001

    with patch.object(
        module,
        '_run_git',
        return_value=_completed(returncode=2, stderr='bad ref'),
    ), pytest.raises(RuntimeError, match='Failed to compare refs'):
        module._is_ancestor(tmp_path, older='master', newer='dev')  # noqa: SLF001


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
            _completed(stdout='https://example.test/repo.git\n'),
            _completed(stdout='abc123\n'),
            _completed(stdout='abc123\n'),
            _completed(stdout='abc123\n'),
            _completed(),
            _completed(stdout='base123\n'),
            _completed(stdout=''),
            _completed(stdout='c1\nc2\n'),
            _completed(stdout=''),
            _completed(),
            _completed(),
            _completed(stdout='submitsha\n'),
            _completed(),
            _completed(),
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
        return_value=_status(primary),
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
            _completed(stdout='abc123\n'),
            _completed(stdout='abc123\n'),
            _completed(stdout='abc123\n'),
            _completed(),
            _completed(stdout='base123\n'),
            _completed(stdout=''),
            _completed(stdout=''),
            _completed(),
            _completed(stdout='submitsha\n'),
            _completed(),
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
        return_value=_status(primary),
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
