"""Tests for control-plane worktree mutation guards."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_cli.control_plane.core.worktree as module

# ============================================================================
# Tests
# ============================================================================


def test_checkout_single_writer_error_uses_current_agent_id(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}

    def describe(root: Path, *, current_agent_id: str) -> str:
        captured['root'] = root
        captured['current_agent_id'] = current_agent_id
        return ''

    monkeypatch.delenv('AGENT_ID', raising=False)
    monkeypatch.setattr(module, 'describe_shared_checkout_writer_conflict', describe)

    assert module.checkout_single_writer_error(tmp_path, current_agent_id='agent-a') == ''
    assert captured['root'] == tmp_path.resolve()
    assert captured['current_agent_id'] == 'agent-a'


def test_checkout_single_writer_error_does_not_silently_authorize_unknown_writer(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}

    def describe(_root: Path, *, current_agent_id: str) -> str:
        captured['current_agent_id'] = current_agent_id
        return 'conflicting active writer leases'

    monkeypatch.delenv('AGENT_ID', raising=False)
    monkeypatch.setattr(module, 'describe_shared_checkout_writer_conflict', describe)

    message = module.checkout_single_writer_error(tmp_path)

    assert captured['current_agent_id']
    assert 'conflicting active writer leases' in message
    assert 'Current writer identity is unknown' in message
