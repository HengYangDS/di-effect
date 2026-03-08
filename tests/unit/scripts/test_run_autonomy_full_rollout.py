"""Tests for scripts.maintenance.run_p0_p13_rollout."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import run_p0_p13_rollout

# ============================================================================
# Tests
# ============================================================================


def test_phase_commands_include_all_p0_to_p13_labels():
    commands = run_p0_p13_rollout._phase_commands(fast=False)  # noqa: SLF001
    phases = {str(row['phase']) for row in commands}
    assert phases == {
        'P0',
        'P1',
        'P2',
        'P3',
        'P4',
        'P5',
        'P6',
        'P7',
        'P8',
        'P9',
        'P10',
        'P11',
        'P12',
        'P13',
    }
    assert any(row['label'] == 'ci pipeline parity lane' for row in commands)


def test_phase_commands_fast_uses_lightweight_controls():
    commands = run_p0_p13_rollout._phase_commands(fast=True)  # noqa: SLF001
    doctor_row = next(row for row in commands if row['label'] == 'docker runtime doctor')
    doctor_strict_row = next(row for row in commands if row['label'] == 'runtime doctor strict')
    ci_row = next(row for row in commands if row['label'] == 'ci pipeline parity lane')
    py36_row = next(row for row in commands if row['label'] == 'py36 compatibility fast gate')
    ingest_row = next(row for row in commands if row['label'] == 'ingest external knowledge')
    diff_row = next(row for row in commands if row['label'] == 'convergence diff validation')
    shim_row = next(row for row in commands if row['label'] == 'shim and deprecated surface check')
    weekly_row = next(row for row in commands if row['label'] == 'governance weekly report')
    assert '--no-exclusive' in doctor_row['command']
    assert '--no-exclusive' in doctor_strict_row['command']
    assert '--mode' in ci_row['command']
    assert 'fast' in ci_row['command']
    assert '--changed-only' in py36_row['command']
    assert '--max-sources' in ingest_row['command']
    assert '5' in ingest_row['command']
    assert '--tests-fast' in diff_row['command']
    assert '--full-scope' not in shim_row['command']
    assert 'scripts.maintenance.generate_governance_weekly_report' in ' '.join(
        weekly_row['command']
    )
