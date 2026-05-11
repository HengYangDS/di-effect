"""Tests for Temporal runtime governance checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.runtime.checks.cli.temporal.governance as module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


class _Spec:
    """Minimal command-plane spec test double."""

    def __init__(self, module_name: str) -> None:
        self.module = module_name


def _write_temporal_registry_file(root: Path) -> None:
    write_text_fixture(root / module._TEMPORAL_COMMAND_REGISTRY_PATH, '{"groups": []}\n')


def _expected_module(tool_id: str) -> str:
    return module._REQUIRED_TEMPORAL_COMMAND_REGISTRY_BINDINGS[tool_id]


# ============================================================================
# Tests
# ============================================================================


def test_temporal_command_registry_policy_accepts_registered_bindings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_temporal_registry_file(tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_command_plane_command_spec_for_tool',
        lambda tool_id: _Spec(_expected_module(tool_id)),
    )

    assert module._check_temporal_command_registry_policy(tmp_path) == []


def test_temporal_command_registry_policy_reports_missing_specs(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_temporal_registry_file(tmp_path)
    missing_tool_id = 'repo.temporal.worker'

    def resolve(tool_id: str) -> object:
        if tool_id == missing_tool_id:
            return None
        return _Spec(_expected_module(tool_id))

    monkeypatch.setattr(module, 'resolve_command_plane_command_spec_for_tool', resolve)

    assert module._check_temporal_command_registry_policy(tmp_path) == [
        (
            'temporal_command_policy_mismatch:repo.temporal.worker:'
            f'{module._TEMPORAL_COMMAND_REGISTRY_PATH}'
        )
    ]


def test_temporal_command_registry_policy_reports_wrong_modules(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_temporal_registry_file(tmp_path)
    wrong_tool_id = 'repo.temporal.cycle'

    def resolve(tool_id: str) -> object:
        if tool_id == wrong_tool_id:
            return _Spec('di_effect_tooling.repo.temporal_runtime.removed')
        return _Spec(_expected_module(tool_id))

    monkeypatch.setattr(module, 'resolve_command_plane_command_spec_for_tool', resolve)

    assert module._check_temporal_command_registry_policy(tmp_path) == [
        (
            'temporal_command_policy_mismatch:repo.temporal.cycle:'
            f'{module._TEMPORAL_COMMAND_REGISTRY_PATH}'
        )
    ]
