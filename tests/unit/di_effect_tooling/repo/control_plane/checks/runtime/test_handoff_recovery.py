"""Tests for handoff recovery contract checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.control_plane.checks.runtime.handoff_recovery as module

# ============================================================================
# Tests
# ============================================================================


def test_missing_handoff_recovery_contract_passes_empty_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    assert module._run_contract_check() == 0


def test_missing_handoff_recovery_contract_fails_when_batches_exist(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    batch = tmp_path / module.DEFAULT_HANDOFF_ROOT / '2026-05-21-demo'
    batch.mkdir(parents=True)

    assert module._run_contract_check() == 1
