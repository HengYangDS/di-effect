"""Tests for handoff recovery contract reporting."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.control_plane.reports.handoff_recovery as module
from di_effect_core.runtime.clock.frozen import FrozenClock
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._json import load_json_mapping_file
from tests._tooling_output_capture import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_build_handoff_recovery_contract_uses_explicit_generated_time(
    tmp_path: Path,
) -> None:
    payload = module.build_handoff_recovery_contract(
        tmp_path,
        generated_at_utc='2026-06-08T00:00:00Z',
        handoff_root=Path('var/session-handoff'),
    )

    assert payload['generated_at_utc'] == '2026-06-08T00:00:00Z'
    assert payload['required_files'] == []


def test_run_supplies_generated_time_from_core_clock(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    output = Path('var/artifacts/handoff-recovery.json')
    args = RuntimeNamespace(
        output=(tmp_path / output).as_posix(),
        handoff_root='var/session-handoff',
        check=False,
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    exit_code = module._run(  # noqa: SLF001
        args,
        clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0),
    )

    payload = load_json_mapping_file(tmp_path / output)

    assert exit_code == 0
    assert payload['generated_at_utc'] == '2023-11-14T22:13:20Z'
    assert messages == ['Handoff recovery contract written: var/artifacts/handoff-recovery.json']
