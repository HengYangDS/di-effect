"""Tests for the worktree single-writer policy check."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.worktree.single_writer as module

# ============================================================================
# Tests
# ============================================================================


def test_single_writer_check_fails_on_writer_lease_conflict(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'describe_shared_checkout_writer_conflict', lambda _root: 'lease')

    result = module._evaluate(root=tmp_path, env={})  # noqa: SLF001

    assert result.status == 'fail'
    assert result.issues == ('lease',)


def test_single_writer_check_allows_process_diagnostics_without_conflict(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'describe_shared_checkout_writer_conflict', lambda _root: '')
    monkeypatch.setattr(
        module,
        'describe_shared_checkout_session_diagnostics',
        lambda _root: 'Peer process diagnostics only.',
    )

    result = module._evaluate(root=tmp_path, env={})  # noqa: SLF001

    assert result.status == 'pass'
    assert 'validated no conflicting active writer leases' in result.detail
    assert 'Peer process diagnostics only.' in result.detail
