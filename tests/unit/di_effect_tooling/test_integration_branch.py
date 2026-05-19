"""Tests for di_effect_tooling.repo.task_branch.integration.refs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_branch.integration.refs as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_authoritative_integration_ref_prefers_local_when_only_local_exists(
    tmp_path: Path,
) -> None:
    def _fake_ref_exists(_root: Path, ref: str) -> bool:
        return ref == 'refs/heads/dev'

    with patch.object(module, 'git_ref_exists', side_effect=_fake_ref_exists):
        result = module.resolve_authoritative_integration_ref(tmp_path, branch_name='dev')

    assert result == 'dev'


def test_resolve_authoritative_integration_ref_prefers_remote_when_only_remote_exists(
    tmp_path: Path,
) -> None:
    def _fake_ref_exists(_root: Path, ref: str) -> bool:
        return ref == 'refs/remotes/origin/dev'

    with patch.object(module, 'git_ref_exists', side_effect=_fake_ref_exists):
        result = module.resolve_authoritative_integration_ref(tmp_path, branch_name='dev')

    assert result == 'origin/dev'


def test_resolve_authoritative_integration_ref_prefers_remote_when_remote_is_descendant(
    tmp_path: Path,
) -> None:
    with (
        patch.object(module, 'git_ref_exists', return_value=True),
        patch.object(
            module,
            'git_is_ancestor',
            return_value=True,
        ) as git_is_ancestor,
    ):
        result = module.resolve_authoritative_integration_ref(tmp_path, branch_name='dev')

    assert result == 'origin/dev'
    assert git_is_ancestor.call_args[1] == {'older': 'dev', 'newer': 'origin/dev'}


def test_resolve_authoritative_integration_ref_prefers_local_when_local_is_descendant(
    tmp_path: Path,
) -> None:
    with (
        patch.object(module, 'git_ref_exists', return_value=True),
        patch.object(
            module,
            'git_is_ancestor',
            side_effect=[False, True],
        ),
    ):
        result = module.resolve_authoritative_integration_ref(tmp_path, branch_name='dev')

    assert result == 'dev'


def test_resolve_authoritative_integration_ref_prefers_remote_when_only_remote_has_unique_patches(
    tmp_path: Path,
) -> None:
    with (
        patch.object(module, 'git_ref_exists', return_value=True),
        patch.object(
            module,
            'git_is_ancestor',
            side_effect=[False, False],
        ),
        patch.object(
            module,
            'git_has_unique_patch_commits',
            side_effect=[False, True],
        ),
    ):
        result = module.resolve_authoritative_integration_ref(tmp_path, branch_name='dev')

    assert result == 'origin/dev'


def test_resolve_authoritative_integration_ref_rejects_true_divergence(tmp_path: Path) -> None:
    with (
        patch.object(module, 'git_ref_exists', return_value=True),
        patch.object(
            module,
            'git_is_ancestor',
            side_effect=[False, False],
        ),
        patch.object(
            module,
            'git_has_unique_patch_commits',
            side_effect=[True, True],
        ),
        pytest.raises(RuntimeError, match='diverged'),
    ):
        module.resolve_authoritative_integration_ref(tmp_path, branch_name='dev')


def test_build_integration_checkout_args_resets_local_branch_to_authoritative_remote() -> None:
    with patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ):
        result = module.build_integration_checkout_args(Path('C:/repo'), branch_name='dev')

    assert result == ['checkout', '-B', 'dev', 'origin/dev']


def test_build_integration_checkout_args_uses_local_branch_when_authoritative() -> None:
    with patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='dev',
    ):
        result = module.build_integration_checkout_args(Path('C:/repo'), branch_name='dev')

    assert result == ['checkout', 'dev']
