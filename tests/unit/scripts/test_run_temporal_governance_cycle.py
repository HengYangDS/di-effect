"""Tests for scripts.maintenance.run_temporal_governance_cycle."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import run_temporal_governance_cycle as module

# ============================================================================
# Tests
# ============================================================================


def test_phase_commands_cover_temporal_governance_cycle_phases_for_unattended_profile():
    commands = module._phase_commands(profile='unattended')  # noqa: SLF001
    phases = {str(row['phase']) for row in commands}
    assert phases == {
        'governance_bootstrap',
        'runtime_resilience',
        'temporal_capacity',
        'observability',
        'governance_reporting',
    }
    assert any(row['label'] == 'check temporal runtime governance' for row in commands)
    assert any(row['label'] == 'generate temporal capacity report' for row in commands)
    assert any(row['label'] == 'capture runtime process inventory' for row in commands)


def test_phase_commands_monthly_includes_process_audit_and_boundary_checks():
    commands = module._phase_commands(profile='monthly')  # noqa: SLF001
    audit_row = next(row for row in commands if row['label'] == 'audit process lifecycle strict')
    boundary_row = next(row for row in commands if row['label'] == 'check execution boundary')
    spec_row = next(row for row in commands if row['label'] == 'check spec delta')
    assert '--strict' in audit_row['command']
    assert 'scripts.checks.check_execution_boundary' in ' '.join(boundary_row['command'])
    assert 'scripts.checks.check_spec_deltas' in ' '.join(spec_row['command'])


def test_normalize_profile_aliases_and_validation():
    assert module._normalize_profile('weekly') == 'weekly'  # noqa: SLF001
    assert module._normalize_profile('month') == 'monthly'  # noqa: SLF001
    assert module._normalize_profile('') == 'unattended'  # noqa: SLF001
