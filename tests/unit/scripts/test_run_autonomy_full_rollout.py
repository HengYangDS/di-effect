"""Tests for scripts.maintenance.run_autonomy_full_rollout."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import pytest

from scripts.maintenance import run_autonomy_full_rollout
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_stage_commands_include_all_autonomy_full_stage_labels():
    commands = run_autonomy_full_rollout._stage_commands(profile='full')  # noqa: SLF001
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
    assert any(row['label'] == 'tune refactor opportunity weights' for row in commands)
    assert any(row['label'] == 'tune refactor sync policy' for row in commands)


def test_stage_commands_sync_steps_use_policy_json():
    commands = run_autonomy_full_rollout._stage_commands(profile='full')  # noqa: SLF001
    refactor_sync_rows = [row for row in commands if row['label'] == 'sync refactor tasks']
    skill_sync_rows = [row for row in commands if row['label'] == 'sync skill evolution tasks']
    assert len(refactor_sync_rows) >= 1
    assert len(skill_sync_rows) >= 1
    assert all('--policy-json' in row['command'] for row in refactor_sync_rows)
    assert all(
        'var/artifacts/refactor/opportunity_sync_policy.json' in row['command']
        for row in refactor_sync_rows
    )
    assert all('--policy-json' in row['command'] for row in skill_sync_rows)
    assert all(
        'var/artifacts/skills/opportunity_sync_policy.json' in row['command']
        for row in skill_sync_rows
    )


def test_stage_commands_fast_uses_lightweight_controls():
    commands = run_autonomy_full_rollout._stage_commands(profile='fast')  # noqa: SLF001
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
        profile='full',
        ci_emulators_mode='both',
    )
    helper_image = run_autonomy_full_rollout.autonomy_gate_image()
    helper_row = next(
        row
        for row in commands
        if row['label'] == 'verify gitlab-ci-local helper image availability'
    )
    matrix_row = next(row for row in commands if row['label'] == 'run CI emulators gate')
    assert int(matrix_row['max_attempts']) >= 2
    helper_command = list(helper_row['command'])
    assert helper_command[-3:] == ['image', 'inspect', helper_image]
    patterns = {str(item) for item in list(matrix_row['retry_on_substrings'])}
    assert 'failed to resolve reference' in patterns
    assert 'connectex timeout' in patterns
    command = list(matrix_row['command'])
    assert '--gitlab-extra-arg' in command
    assert 'if-not-present' in command
    assert '--helper-image' in command
    assert helper_image in command
    assert '--concurrency' in command
    assert '1' in command


def test_runtime_matrix_stage_defaults_to_readiness_check_for_speed():
    commands = run_autonomy_full_rollout._stage_commands(profile='full')  # noqa: SLF001
    matrix_row = next(row for row in commands if row['label'] == 'run CI emulators gate')
    assert matrix_row['command'][-1] == 'check'


def test_stage_commands_avoid_duplicate_policy_and_collaboration_gates():
    commands = run_autonomy_full_rollout._stage_commands(profile='full')  # noqa: SLF001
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


def test_stage_commands_smoke_profile_uses_minimal_core_convergence_subset():
    commands = run_autonomy_full_rollout._stage_commands(profile='smoke')  # noqa: SLF001
    labels = [str(row['label']) for row in commands]
    assert labels == [
        'docker runtime doctor',
        'verify gitlab-ci-local helper image availability',
        'run CI emulators gate',
        'format selection policy check',
        'py36 compatibility fast gate',
        'convergence diff validation',
        'collaboration hardening gate',
        'cleanup gitlab-ci-local transient builds (final)',
        'final policy gate',
    ]
    assert 'run tox docker matrix' not in labels
    assert 'ingest external knowledge' not in labels


def test_non_full_profile_rejects_strict_ci_emulator_mode():
    with pytest.raises(ValueError, match='profile=full'):
        run_autonomy_full_rollout._stage_commands(  # noqa: SLF001
            profile='fast',
            ci_emulators_mode='both',
        )


def test_unknown_profile_raises_value_error():
    with pytest.raises(ValueError, match='profile must be one of'):
        run_autonomy_full_rollout._stage_commands(profile='invalid')  # noqa: SLF001


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'run_autonomy_full_rollout.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'profile = "smoke"',
                'fail_fast = false',
                'ci_emulators_mode = "check"',
                'report_path = "var/artifacts/autonomy/custom_full.json"',
                'runtime_matrix_max_attempts = 4',
                'runtime_matrix_retry_delay_seconds = 10.0',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_RUN_AUTONOMY_FULL_ROLLOUT_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(run_autonomy_full_rollout)
    try:
        assert reloaded._DEFAULTS.profile == 'smoke'  # noqa: SLF001
        assert reloaded._DEFAULTS.fail_fast is False  # noqa: SLF001
        assert reloaded._DEFAULTS.ci_emulators_mode == 'check'  # noqa: SLF001
        assert reloaded._DEFAULTS.report_path == 'var/artifacts/autonomy/custom_full.json'  # noqa: SLF001
        assert reloaded._DEFAULTS.runtime_matrix_max_attempts == 4  # noqa: SLF001
        assert reloaded._DEFAULTS.runtime_matrix_retry_delay_seconds == 10.0  # noqa: SLF001
    finally:
        monkeypatch.delenv('DI_EFFECT_RUN_AUTONOMY_FULL_ROLLOUT_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
