"""Tests for scripts.maintenance.run_autonomy_full_rollout."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import run_autonomy_full_rollout

# ============================================================================
# Tests
# ============================================================================


def test_stage_commands_include_all_autonomy_full_stage_labels():
    commands = run_autonomy_full_rollout._stage_commands(fast=False)  # noqa: SLF001
    stages = {str(row['stage']) for row in commands}
    assert stages == {
        'baseline',
        'opportunity_discovery',
        'refactor_sync',
        'architecture',
        'runtime_matrix',
        'learning_loop',
        'governance_consistency',
        'agent_planning',
        'runtime_hardening',
        'format_governance',
        'ci_parity',
        'memory_learning',
        'task_sync',
        'convergence',
    }
    assert any(row['label'] == 'ci pipeline parity lane' for row in commands)


def test_stage_commands_fast_uses_lightweight_controls():
    commands = run_autonomy_full_rollout._stage_commands(fast=True)  # noqa: SLF001
    doctor_row = next(row for row in commands if row['label'] == 'docker runtime doctor')
    doctor_strict_row = next(row for row in commands if row['label'] == 'runtime doctor strict')
    ci_row = next(row for row in commands if row['label'] == 'ci pipeline parity lane')
    py36_row = next(row for row in commands if row['label'] == 'py36 compatibility fast gate')
    ingest_row = next(row for row in commands if row['label'] == 'ingest external knowledge')
    diff_row = next(row for row in commands if row['label'] == 'convergence diff validation')
    shim_row = next(row for row in commands if row['label'] == 'shim and deprecated surface check')
    weekly_row = next(row for row in commands if row['label'] == 'governance weekly report')
    final_policy_row = next(row for row in commands if row['label'] == 'final policy gate')
    assert '--no-exclusive' in doctor_row['command']
    assert '--no-exclusive' in doctor_strict_row['command']
    assert '--mode' in ci_row['command']
    assert 'fast' in ci_row['command']
    assert '--skip-pre-commit' in ci_row['command']
    assert '--skip-policy' in ci_row['command']
    assert '--skip-tests' in ci_row['command']
    assert '--changed-only' in py36_row['command']
    assert '--max-sources' in ingest_row['command']
    assert '5' in ingest_row['command']
    assert '--tests-fast' in diff_row['command']
    assert '--full-scope' not in shim_row['command']
    assert 'scripts.maintenance.generate_governance_weekly_report' in ' '.join(
        weekly_row['command']
    )
    assert '--fast' in final_policy_row['command']


def test_runtime_matrix_stage_is_retry_enabled():
    commands = run_autonomy_full_rollout._stage_commands(  # noqa: SLF001
        fast=False,
        ci_emulators_mode='both',
    )
    helper_row = next(
        row
        for row in commands
        if row['label'] == 'verify gitlab-ci-local helper image availability'
    )
    matrix_row = next(row for row in commands if row['label'] == 'run CI emulators gate')
    assert int(matrix_row['max_attempts']) >= 2
    helper_command = list(helper_row['command'])
    assert helper_command[-3:] == ['image', 'inspect', 'di-effect-autonomy-gate:local']
    patterns = {str(item) for item in list(matrix_row['retry_on_substrings'])}
    assert 'failed to resolve reference' in patterns
    assert 'connectex timeout' in patterns
    command = list(matrix_row['command'])
    assert '--gitlab-extra-arg' in command
    assert 'if-not-present' in command
    assert '--helper-image' in command
    assert 'di-effect-autonomy-gate:local' in command
    assert '--concurrency' in command
    assert '1' in command


def test_runtime_matrix_stage_defaults_to_readiness_check_for_speed():
    commands = run_autonomy_full_rollout._stage_commands(fast=False)  # noqa: SLF001
    matrix_row = next(row for row in commands if row['label'] == 'run CI emulators gate')
    assert matrix_row['command'][-1] == 'check'


def test_stage_commands_avoid_duplicate_policy_and_collaboration_gates():
    commands = run_autonomy_full_rollout._stage_commands(fast=False)  # noqa: SLF001
    policy_gate_rows = [
        row for row in commands if 'scripts.run.run_policy' in ' '.join(row['command'])
    ]
    collaboration_rows = [
        row
        for row in commands
        if 'scripts.maintenance.harden_collaboration' in ' '.join(row['command'])
    ]
    assert len(policy_gate_rows) == 1
    assert len(collaboration_rows) == 1
    assert policy_gate_rows[0]['label'] == 'final policy gate'
