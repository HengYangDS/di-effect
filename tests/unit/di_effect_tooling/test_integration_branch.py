"""Tests for di_effect_tooling.repo.integration_branch."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.integration_branch as module


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> SimpleNamespace:
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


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
    with patch.object(module, 'git_ref_exists', return_value=True), patch.object(
        module,
        'run_command',
        return_value=_completed(returncode=0),
    ) as run_command:
        result = module.resolve_authoritative_integration_ref(tmp_path, branch_name='dev')

    assert result == 'origin/dev'
    assert run_command.call_args.args[0] == [
        'git',
        'merge-base',
        '--is-ancestor',
        'dev',
        'origin/dev',
    ]


def test_resolve_authoritative_integration_ref_prefers_local_when_local_is_descendant(
    tmp_path: Path,
) -> None:
    calls = iter(
        [
            _completed(returncode=1),
            _completed(returncode=0),
        ]
    )

    with patch.object(module, 'git_ref_exists', return_value=True), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(calls),
    ):
        result = module.resolve_authoritative_integration_ref(tmp_path, branch_name='dev')

    assert result == 'dev'


def test_resolve_authoritative_integration_ref_prefers_remote_when_only_remote_has_unique_patches(
    tmp_path: Path,
) -> None:
    calls = iter(
        [
            _completed(returncode=1),
            _completed(returncode=1),
            _completed(returncode=0, stdout='- abc123\n'),
            _completed(returncode=0, stdout='+ def456\n'),
        ]
    )

    with patch.object(module, 'git_ref_exists', return_value=True), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(calls),
    ):
        result = module.resolve_authoritative_integration_ref(tmp_path, branch_name='dev')

    assert result == 'origin/dev'


def test_resolve_authoritative_integration_ref_rejects_true_divergence(tmp_path: Path) -> None:
    calls = iter(
        [
            _completed(returncode=1),
            _completed(returncode=1),
            _completed(returncode=0, stdout='+ abc123\n'),
            _completed(returncode=0, stdout='+ def456\n'),
        ]
    )

    with patch.object(module, 'git_ref_exists', return_value=True), patch.object(
        module,
        'run_command',
        side_effect=lambda *args, **kwargs: next(calls),
    ), pytest.raises(RuntimeError, match='diverged'):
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
