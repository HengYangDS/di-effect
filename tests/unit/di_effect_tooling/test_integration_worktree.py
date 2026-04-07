"""Tests for di_effect_tooling.repo.integration_worktree."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.integration_worktree as module
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo

# ============================================================================
# Helpers
# ============================================================================


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> SimpleNamespace:
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def _status(primary_root: Path, current_root: Path) -> PrimaryWorktreeStatus:
    return PrimaryWorktreeStatus(
        current_root=current_root,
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
            path=current_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=(primary_root == current_root),
        ),
        primary_is_current=(primary_root == current_root),
        primary_is_dirty=False,
        primary_matches_expected=True,
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_default_integration_worktree_path_uses_primary_root_name(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'

    result = module.build_default_integration_worktree_path(primary, 'dev')

    assert result == tmp_path / 'di-effect-integration-dev'


def test_normalize_integration_worktree_branch_rejects_release_branch() -> None:
    with pytest.raises(ValueError, match='release branch'):
        module.normalize_integration_worktree_branch_name('master')


def test_normalize_integration_worktree_branch_uses_primary_branch_when_blank(
    monkeypatch,
) -> None:
    monkeypatch.setattr(module, 'primary_integration_branch', lambda: 'dev')
    monkeypatch.setattr(module, 'is_integration_branch', lambda value: value == 'dev')

    assert module.normalize_integration_worktree_branch_name('') == 'integration/dev'


def test_normalize_integration_worktree_branch_accepts_prefixed_branch() -> None:
    assert module.normalize_integration_worktree_branch_name('integration/dev') == 'integration/dev'


def test_normalize_integration_worktree_branch_rejects_nested_suffix() -> None:
    with pytest.raises(ValueError, match='integration/\\* naming'):
        module.normalize_integration_worktree_branch_name('integration/dev/topic')


def test_normalize_integration_worktree_branch_rejects_unconfigured_branch(
    monkeypatch,
) -> None:
    monkeypatch.setattr(module, 'is_integration_branch', lambda _value: False)

    with pytest.raises(ValueError, match='configured integration branch'):
        module.normalize_integration_worktree_branch_name('dev')


def test_ensure_integration_worktree_reuses_existing_active_branch(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-integration-dev'
    status = _status(primary, primary)
    worktrees = (
        status.primary_worktree,
        WorktreeInfo(
            path=linked,
            head='def456',
            branch='integration/dev',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with patch.object(
        module,
        'repair_primary_worktree_branch',
        return_value=status,
    ), patch.object(
        module,
        'list_git_worktrees',
        return_value=worktrees,
    ), patch.object(
        module,
        '_repair_integration_branch_upstream',
    ):
        result = module.ensure_integration_worktree(primary, current_root=primary)

    assert result.created is False
    assert result.reused_existing is True
    assert result.worktree_path == linked.resolve()
    assert result.worktree_branch == 'integration/dev'


def test_ensure_integration_worktree_creates_new_branch_from_authoritative_ref(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    target = tmp_path / 'di-effect-integration-dev'
    status = _status(primary, primary)

    with patch.object(
        module,
        'repair_primary_worktree_branch',
        side_effect=[status, status],
    ), patch.object(
        module,
        'list_git_worktrees',
        return_value=(status.primary_worktree,),
    ), patch.object(
        module,
        'git_ref_exists',
        return_value=False,
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        return_value=_completed(),
    ) as run_command, patch.object(
        module,
        '_repair_integration_branch_upstream',
    ) as repair_upstream:
        result = module.ensure_integration_worktree(
            primary,
            current_root=primary,
            target_path=target,
        )

    assert result.created is True
    assert result.reused_existing is False
    assert result.worktree_path == target.resolve()
    assert run_command.call_args.args[0] == [
        'git',
        'worktree',
        'add',
        '--no-track',
        '-b',
        'integration/dev',
        str(target.resolve()),
        'origin/dev',
    ]
    repair_upstream.assert_called_once_with(
        primary,
        branch_name='integration/dev',
        expected_branch='dev',
    )


def test_ensure_integration_worktree_rejects_conflicting_existing_target(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-integration-dev'
    other = tmp_path / 'elsewhere'
    status = _status(primary, primary)
    worktrees = (
        status.primary_worktree,
        WorktreeInfo(
            path=linked,
            head='def456',
            branch='integration/dev',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with patch.object(
        module,
        'repair_primary_worktree_branch',
        return_value=status,
    ), patch.object(
        module,
        'list_git_worktrees',
        return_value=worktrees,
    ), pytest.raises(RuntimeError, match='refusing conflicting target'):
        module.ensure_integration_worktree(
            primary,
            current_root=primary,
            target_path=other,
        )


def test_ensure_integration_worktree_uses_evaluate_when_repair_disabled(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    target = tmp_path / 'di-effect-integration-dev'
    status = _status(primary, primary)

    with patch.object(module, 'repair_primary_worktree_branch') as repair_primary, patch.object(
        module,
        'evaluate_primary_worktree_branch',
        side_effect=[status, status],
    ) as evaluate_primary, patch.object(
        module,
        'list_git_worktrees',
        return_value=(status.primary_worktree,),
    ), patch.object(
        module,
        'git_ref_exists',
        return_value=True,
    ), patch.object(
        module,
        'run_command',
        return_value=_completed(),
    ) as run_command, patch.object(
        module,
        '_repair_integration_branch_upstream',
    ):
        result = module.ensure_integration_worktree(
            primary,
            current_root=primary,
            target_path=target,
            repair_primary=False,
        )

    assert result.created is True
    assert repair_primary.call_count == 0
    assert evaluate_primary.call_count == 2
    assert run_command.call_args.args[0] == [
        'git',
        'worktree',
        'add',
        str(target.resolve()),
        'integration/dev',
    ]


def test_ensure_integration_worktree_raises_when_worktree_add_fails(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    target = tmp_path / 'di-effect-integration-dev'
    status = _status(primary, primary)

    with patch.object(
        module,
        'repair_primary_worktree_branch',
        side_effect=[status],
    ), patch.object(
        module,
        'list_git_worktrees',
        return_value=(status.primary_worktree,),
    ), patch.object(
        module,
        'git_ref_exists',
        return_value=False,
    ), patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        return_value=_completed(returncode=1, stderr='boom'),
    ), pytest.raises(RuntimeError, match='git worktree add failed: boom'):
        module.ensure_integration_worktree(
            primary,
            current_root=primary,
            target_path=target,
        )


def test_resolve_integration_worktree_start_ref_wraps_runtime_error(
    tmp_path: Path,
) -> None:
    with patch.object(
        module,
        'resolve_authoritative_integration_ref',
        side_effect=RuntimeError('missing ref'),
    ), pytest.raises(RuntimeError, match='Unable to resolve integration worktree base ref'):
        module._resolve_integration_worktree_start_ref(  # noqa: SLF001
            tmp_path,
            integration_branch='dev',
        )


def test_repair_integration_branch_upstream_unsets_matching_upstream(
    tmp_path: Path,
) -> None:
    with patch.object(
        module,
        '_resolve_branch_upstream',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        return_value=_completed(),
    ) as run_command:
        module._repair_integration_branch_upstream(  # noqa: SLF001
            tmp_path,
            branch_name='integration/dev',
            expected_branch='dev',
        )

    assert run_command.call_args.args[0] == [
        'git',
        'branch',
        '--unset-upstream',
        'integration/dev',
    ]


def test_repair_integration_branch_upstream_raises_when_unset_fails(
    tmp_path: Path,
) -> None:
    with patch.object(
        module,
        '_resolve_branch_upstream',
        return_value='origin/dev',
    ), patch.object(
        module,
        'run_command',
        return_value=_completed(returncode=1, stderr='blocked'),
    ), pytest.raises(RuntimeError, match='Failed to clear integration branch upstream'):
        module._repair_integration_branch_upstream(  # noqa: SLF001
            tmp_path,
            branch_name='integration/dev',
            expected_branch='dev',
        )


def test_resolve_branch_upstream_raises_when_git_fails(tmp_path: Path) -> None:
    with patch.object(
        module,
        'run_command',
        return_value=_completed(returncode=1, stderr='missing'),
    ), pytest.raises(RuntimeError, match='Unable to inspect upstream'):
        module._resolve_branch_upstream(tmp_path, branch_name='integration/dev')  # noqa: SLF001


def test_assert_integration_worktree_target_available_allows_empty_directory(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'empty'
    target.mkdir()

    module._assert_integration_worktree_target_available((), target)  # noqa: SLF001


def test_assert_integration_worktree_target_available_rejects_used_path(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'used'
    target.mkdir()
    worktrees = (
        WorktreeInfo(
            path=target,
            head='def456',
            branch='integration/dev',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with pytest.raises(RuntimeError, match='already in use'):
        module._assert_integration_worktree_target_available(worktrees, target)  # noqa: SLF001


def test_assert_integration_worktree_target_available_rejects_nonempty_directory(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'nonempty'
    target.mkdir()
    (target / 'marker.txt').write_text('x', encoding='utf-8')

    with pytest.raises(RuntimeError, match='already exists and is not empty'):
        module._assert_integration_worktree_target_available((), target)  # noqa: SLF001
