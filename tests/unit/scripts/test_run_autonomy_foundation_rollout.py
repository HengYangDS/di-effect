"""Tests for scripts.maintenance.run_autonomy_foundation_rollout."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import run_autonomy_foundation_rollout

# ============================================================================
# Tests
# ============================================================================


def test_stage_commands_include_all_foundation_stage_labels():
    commands = run_autonomy_foundation_rollout._stage_commands(fast=False)  # noqa: SLF001
    stages = {row['stage'] for row in commands}
    assert stages == {
        'baseline',
        'opportunity_discovery',
        'refactor_sync',
        'architecture',
        'runtime_matrix',
        'learning_loop',
        'governance_consistency',
    }
    tox_row = next(row for row in commands if row['label'] == 'run tox docker matrix')
    command = list(tox_row['command'])
    assert command[:2] == ['docker', 'compose']
    assert 'runtime' in command


def test_stage_commands_fast_uses_partial_tox_matrix():
    commands = run_autonomy_foundation_rollout._stage_commands(fast=True)  # noqa: SLF001
    tox_row = next(row for row in commands if row['label'] == 'run tox docker matrix')
    policy_row = next(row for row in commands if row['label'] == 'policy gate')
    command = list(tox_row['command'])
    assert command[:2] == ['docker', 'compose']
    assert 'runtime' in command
    assert 'tox' in command
    assert '-av' in command
    assert '--fast' in policy_row['command']


def test_stage_commands_runtime_doctor_disables_exclusive_conflict_check():
    commands = run_autonomy_foundation_rollout._stage_commands(fast=True)  # noqa: SLF001
    doctor_row = next(row for row in commands if row['label'] == 'docker runtime doctor')
    command = list(doctor_row['command'])
    assert '--no-exclusive' in command


def test_runtime_matrix_stage_is_retry_enabled():
    commands = run_autonomy_foundation_rollout._stage_commands(  # noqa: SLF001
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
    commands = run_autonomy_foundation_rollout._stage_commands(fast=False)  # noqa: SLF001
    matrix_row = next(row for row in commands if row['label'] == 'run CI emulators gate')
    assert matrix_row['command'][-1] == 'check'
