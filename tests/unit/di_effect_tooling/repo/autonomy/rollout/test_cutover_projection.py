"""Tests for cutover projection from declarative rollout specs."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.autonomy.rollout.assembly.cutover.context as context_module
import di_effect_tooling.repo.autonomy.rollout.assembly.cutover.projection as module

# ============================================================================
# Private Helpers
# ============================================================================


def _labels(rows: object) -> object:
    return [str(row['label']) for row in rows]


def _row(rows: object, label: str) -> object:
    return next(item for item in rows if item['label'] == label)


# ============================================================================
# Tests
# ============================================================================


def test_stage_commands_fast_uses_changed_only_residue_marker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(context_module, 'default_master_provider', lambda: 'control_plane')
    monkeypatch.setattr(context_module, 'default_adapter_provider', lambda _provider: 'gitlab')
    monkeypatch.setattr(context_module, 'mcp_profile_for_provider', lambda _provider: 'default')

    rows = module.build_cutover_stage_commands(fast=True)
    residue_row = _row(rows, 'residue boundary gate')
    docos_row = _row(rows, 'docos rollout check lane')

    assert '--changed-only' in residue_row['command']
    assert '--full-scope' not in residue_row['command']
    assert docos_row['expected_exit_codes'] == [0, 1]


def test_stage_commands_full_uses_full_scope_residue_marker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(context_module, 'default_master_provider', lambda: 'control_plane')
    monkeypatch.setattr(context_module, 'default_adapter_provider', lambda _provider: 'gitlab')
    monkeypatch.setattr(context_module, 'mcp_profile_for_provider', lambda _provider: 'default')

    rows = module.build_cutover_stage_commands(fast=False)
    residue_row = _row(rows, 'residue boundary gate')
    docos_row = _row(rows, 'docos rollout check lane')

    assert '--full-scope' in residue_row['command']
    assert '--exclude-tests' in residue_row['command']
    assert 'expected_exit_codes' not in docos_row


def test_stage_commands_reject_unregistered_optional_gates_from_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(context_module, 'default_master_provider', lambda: 'control_plane')
    monkeypatch.setattr(context_module, 'default_adapter_provider', lambda _provider: 'gitlab')
    monkeypatch.setattr(context_module, 'mcp_profile_for_provider', lambda _provider: 'default')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_STABILITY_WINDOW', '1')

    try:
        module.build_cutover_stage_commands(fast=False)
    except RuntimeError as exc:
        assert 'repo.workflow.stability-window' in str(exc)
    else:
        raise AssertionError('expected unregistered optional cutover gate to fail')
