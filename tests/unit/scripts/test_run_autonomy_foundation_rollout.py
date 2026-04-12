"""Tests for scripts.maintenance.run_autonomy_foundation_rollout."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from scripts.maintenance import run_autonomy_foundation_rollout
from tests._toml import write_toml_mapping_text_file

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
    assert any(row['label'] == 'tune refactor opportunity weights' for row in commands)
    tox_row = next(row for row in commands if row['label'] == 'run tox docker matrix')
    command = list(tox_row['command'])
    assert command[:2] == ['docker', 'compose']
    assert 'runtime' in command


def test_stage_commands_sync_steps_use_policy_json():
    commands = run_autonomy_foundation_rollout._stage_commands(fast=False)  # noqa: SLF001
    refactor_sync = next(row for row in commands if row['label'] == 'sync refactor tasks')
    skill_sync = next(row for row in commands if row['label'] == 'sync skill evolution tasks')
    assert '--policy-json' in refactor_sync['command']
    assert 'var/artifacts/refactor/opportunity_sync_policy.json' in refactor_sync['command']
    assert '--policy-json' in skill_sync['command']
    assert 'var/artifacts/skills/opportunity_sync_policy.json' in skill_sync['command']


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
    helper_image = run_autonomy_foundation_rollout.autonomy_gate_image()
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
    commands = run_autonomy_foundation_rollout._stage_commands(fast=False)  # noqa: SLF001
    matrix_row = next(row for row in commands if row['label'] == 'run CI emulators gate')
    assert matrix_row['command'][-1] == 'check'


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'run_autonomy_foundation_rollout.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'fast = true',
                'fail_fast = false',
                'ci_emulators_mode = "both"',
                'report_path = "var/artifacts/autonomy/custom_foundation.json"',
                'runtime_matrix_max_attempts = 5',
                'runtime_matrix_retry_delay_seconds = 12.5',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv(
        'DI_EFFECT_RUN_AUTONOMY_FOUNDATION_ROLLOUT_PROFILE_PATH',
        str(profile_path),
    )
    reloaded = importlib.reload(run_autonomy_foundation_rollout)
    try:
        assert reloaded._DEFAULTS.fast is True  # noqa: SLF001
        assert reloaded._DEFAULTS.fail_fast is False  # noqa: SLF001
        assert reloaded._DEFAULTS.ci_emulators_mode == 'both'  # noqa: SLF001
        assert reloaded._DEFAULTS.report_path == 'var/artifacts/autonomy/custom_foundation.json'  # noqa: SLF001
        assert reloaded._DEFAULTS.runtime_matrix_max_attempts == 5  # noqa: SLF001
        assert reloaded._DEFAULTS.runtime_matrix_retry_delay_seconds == 12.5  # noqa: SLF001
    finally:
        monkeypatch.delenv(
            'DI_EFFECT_RUN_AUTONOMY_FOUNDATION_ROLLOUT_PROFILE_PATH',
            raising=False,
        )
        importlib.reload(reloaded)
