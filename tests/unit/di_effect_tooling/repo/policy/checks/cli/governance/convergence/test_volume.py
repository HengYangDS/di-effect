"""Tests for the convergence-volume CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.governance.convergence.volume as module
import di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.control as control
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.records import (
    OwnerVolume,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.records import (
    VolumeSnapshot,
)
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports

# ============================================================================
# Private Helpers
# ============================================================================


def _snapshot() -> VolumeSnapshot:
    return VolumeSnapshot(
        base_ref='dev',
        files=2,
        added=20,
        removed=5,
        net=15,
        owners=(
            OwnerVolume(
                owner='packages/di-effect-tooling',
                files=2,
                added=20,
                removed=5,
                net=15,
            ),
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_main_reports_advisory_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_convergence_volume_snapshot',
        lambda *_args, **_kwargs: _snapshot(),
    )

    assert module.main() == 0
    assert messages == [
        'Convergence volume passed: base dev; files 2; added 20; removed 5; net +15; '
        'top owners: packages/di-effect-tooling +15.'
    ]


def test_main_fails_in_strict_mode(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_convergence_volume_snapshot',
        lambda *_args, **_kwargs: _snapshot(),
    )

    assert module.main(['--strict', '--max-owner-net-lines', '10']) == 1
    assert reports[0][1]['level'] == 'error'
    assert reports[0][1]['report_type'] == 'check_failure'
    assert reports[0][1]['report_title'] == control.CHECK_TITLE
    assert 'net_line_delta:+15' in reports[0][0]
    assert 'owner_net_line_delta:packages/di-effect-tooling:+15' in reports[0][0]


def test_main_rejects_unknown_options(capsys: pytest.CaptureFixture[str]) -> None:
    assert module.main(['--unknown']) == 2

    captured = capsys.readouterr()
    assert 'unsupported option: --unknown' in captured.err
