"""Tests for managed fast-forward helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.branch_promotion.fast_forward as module
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_resolve_default_source_ref_prefers_origin_dev() -> None:
    def _fake_ref_exists(_root: object, ref: object) -> object:  # noqa: ANN001
        return ref == 'origin/dev'

    original = module.git_ref_exists
    try:
        module.git_ref_exists = _fake_ref_exists
        assert module.resolve_default_source_ref(Path.cwd()) == 'origin/dev'
    finally:
        module.git_ref_exists = original


def test_resolve_default_source_ref_falls_back_to_origin_develop() -> None:
    def _fake_ref_exists(_root: object, ref: object) -> object:  # noqa: ANN001
        return ref == 'origin/develop'

    original = module.git_ref_exists
    try:
        module.git_ref_exists = _fake_ref_exists
        assert module.resolve_default_source_ref(Path.cwd()) == 'origin/develop'
    finally:
        module.git_ref_exists = original


def test_resolve_default_target_ref_prefers_remote_default_branch() -> None:
    original_resolve = module.resolve_remote_default_branch
    original_exists = module.git_ref_exists
    try:
        module.resolve_remote_default_branch = lambda _root: 'origin/release'  # noqa: E731
        module.git_ref_exists = lambda _root, ref: ref == 'origin/release'  # noqa: E731
        assert module.resolve_default_target_ref(Path.cwd()) == 'origin/release'
    finally:
        module.resolve_remote_default_branch = original_resolve
        module.git_ref_exists = original_exists


def test_resolve_default_target_ref_returns_none_without_remote_default() -> None:
    original_resolve = module.resolve_remote_default_branch
    original_exists = module.git_ref_exists
    try:
        module.resolve_remote_default_branch = lambda _root: None  # noqa: E731
        module.git_ref_exists = lambda *_args, **_kwargs: (_ for _ in ()).throw(  # noqa: E731
            AssertionError('git_ref_exists must not run when remote default is missing')
        )
        assert module.resolve_default_target_ref(Path.cwd()) is None
    finally:
        module.resolve_remote_default_branch = original_resolve
        module.git_ref_exists = original_exists


def test_fast_forward_requires_source_when_default_resolution_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        '_run_git',
        lambda _root, _args, capture_output=False: command_result(),
    )
    monkeypatch.setattr(module, 'resolve_default_source_ref', lambda _root: None)

    try:
        module.fast_forward_managed_branch(
            tmp_path, source_ref=None, target_ref='origin/main', push=False
        )
    except ValueError as exc:
        assert 'pass --source' in str(exc)
    else:
        raise AssertionError('Expected missing-source validation failure')


def test_fast_forward_validates_without_push(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        '_run_git',
        lambda _root, args, capture_output=False: (
            command_result(stdout='source-sha\n')
            if args == ['rev-parse', 'origin/dev']
            else (
                command_result(stdout='target-sha\n')
                if args == ['rev-parse', 'origin/main']
                else command_result()
            )
        ),
    )
    monkeypatch.setattr(module, 'git_is_ancestor', lambda _root, **_kwargs: True)

    result = module.fast_forward_managed_branch(
        tmp_path,
        source_ref='origin/dev',
        target_ref='origin/main',
        push=False,
    )

    assert result.source_ref == 'origin/dev'
    assert result.target_ref == 'origin/main'
    assert result.already_aligned is False
    assert result.pushed is False


def test_fast_forward_pushes_when_needed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls = []

    def _fake_run_git(_root: object, args: object, capture_output: object = False) -> object:
        calls.append((list(args), capture_output))
        if args[:1] == ['rev-parse']:
            if args[1] == 'origin/dev':
                return command_result(stdout='source-sha\n')
            return command_result(stdout='target-sha\n')
        return command_result()

    monkeypatch.setattr(module, '_run_git', _fake_run_git)
    monkeypatch.setattr(module, 'git_is_ancestor', lambda _root, **_kwargs: True)

    result = module.fast_forward_managed_branch(
        tmp_path,
        source_ref='origin/dev',
        target_ref='origin/main',
        push=True,
        env={'CI_REPOSITORY_URL': 'https://example.invalid/repo.git'},
    )

    assert result.already_aligned is False
    assert result.pushed is True
    assert result.target_branch == 'main'
    assert calls[-1][0] == [
        'push',
        'https://example.invalid/repo.git',
        'origin/dev:refs/heads/main',
    ]


def test_fast_forward_raises_with_fetch_detail(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        '_run_git',
        lambda _root, _args, capture_output=False: command_result(
            returncode=2, stderr='origin unavailable'
        ),
    )

    with pytest.raises(
        RuntimeError,
        match='Failed to fetch refs before syncing managed branches: origin unavailable',
    ):
        module.fast_forward_managed_branch(
            tmp_path,
            source_ref='origin/dev',
            target_ref='origin/main',
            push=False,
        )


def test_fast_forward_raises_with_push_detail(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def _fake_run_git(_root: object, args: object, capture_output: object = False) -> object:
        if args[:1] == ['fetch']:
            return command_result()
        if args[:1] == ['rev-parse']:
            if args[1] == 'origin/dev':
                return command_result(stdout='source-sha\n')
            return command_result(stdout='target-sha\n')
        if args[:1] == ['push']:
            return command_result(returncode=1, stderr='remote rejected update')
        msg = f'Unexpected git args: {args}'
        raise AssertionError(msg)

    monkeypatch.setattr(module, '_run_git', _fake_run_git)
    monkeypatch.setattr(module, 'git_is_ancestor', lambda _root, **_kwargs: True)

    with pytest.raises(
        RuntimeError,
        match='Failed to push fast-forward update to remote: remote rejected update',
    ):
        module.fast_forward_managed_branch(
            tmp_path,
            source_ref='origin/dev',
            target_ref='origin/main',
            push=True,
            env={'CI_REPOSITORY_URL': 'https://example.invalid/repo.git'},
        )
