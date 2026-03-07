"""Tests for scripts.maintenance.run_temporal_governance_cycle."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import run_temporal_governance_cycle as module

# ============================================================================
# Tests
# ============================================================================


def test_phase_commands_cover_p1_to_p5_for_unattended_profile():
    commands = module._phase_commands(profile='unattended')  # noqa: SLF001
    phases = {str(row['phase']) for row in commands}
    assert phases == {'P1', 'P2', 'P3', 'P4', 'P5'}
    assert any(row['label'] == 'check temporal runtime governance' for row in commands)
    assert any(row['label'] == 'generate temporal capacity report' for row in commands)
    assert any(row['label'] == 'capture runtime process inventory' for row in commands)


def test_phase_commands_monthly_includes_process_audit_and_full_policy():
    commands = module._phase_commands(profile='monthly')  # noqa: SLF001
    audit_row = next(row for row in commands if row['label'] == 'audit process lifecycle strict')
    policy_row = next(row for row in commands if row['label'] == 'run policy gate')
    assert '--strict' in audit_row['command']
    assert '--mode' in policy_row['command']
    assert 'full' in policy_row['command']


def test_normalize_profile_aliases_and_validation():
    assert module._normalize_profile('weekly') == 'weekly'  # noqa: SLF001
    assert module._normalize_profile('month') == 'monthly'  # noqa: SLF001
    assert module._normalize_profile('') == 'unattended'  # noqa: SLF001
