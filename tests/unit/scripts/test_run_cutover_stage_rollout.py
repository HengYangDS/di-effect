"""Tests for scripts.maintenance.run_cutover_stage_rollout."""

# ============================================================================
# Imports
# ============================================================================

import os

from scripts.maintenance import run_cutover_stage_rollout

# ============================================================================
# Tests
# ============================================================================


def test_stage_commands_include_all_semantic_stages():
    commands = run_cutover_stage_rollout._stage_commands(fast=False)  # noqa: SLF001
    phases = {str(row['stage']) for row in commands}
    assert phases == {
        'baseline_alignment',
        'provider_readiness',
        'authority_lock',
        'runtime_enforcement',
        'docs_governance',
        'drift_control',
        'legacy_erasure',
        'operational_closeout',
    }
    provider = next(row for row in commands if row['label'] == 'provider boundary gate')
    assert '--require-ready' in provider['command']


def test_stage_commands_fast_relaxes_provider_readiness_and_keeps_gate_rejection_sentinel():
    commands = run_cutover_stage_rollout._stage_commands(fast=True)  # noqa: SLF001
    provider = next(row for row in commands if row['label'] == 'provider boundary gate')
    provider_contract = next(
        row for row in commands if row['label'] == 'provider/adapter contract completeness gate'
    )
    toolchain = next(
        row for row in commands if row['label'] == 'agentic toolchain runtime contract check'
    )
    host_reject = next(
        row for row in commands if row['label'] == 'host docker-gate rejection sentinel'
    )
    docos = next(row for row in commands if row['label'] == 'docos rollout check lane')
    drift_sync = next(row for row in commands if row['label'] == 'specfact drift issue sync lane')
    legacy = next(row for row in commands if row['label'] == 'legacy marker gate')
    assert '--require-ready' not in provider['command']
    assert provider_contract['command'] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.checks.check_work_tracking_provider_contract',
    ]
    assert toolchain['command'] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.checks.check_agentic_toolchain_runtime',
    ]
    assert host_reject['expected_exit_codes'] == [1]
    assert docos['expected_exit_codes'] == [0, 1]
    assert drift_sync['command'] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.maintenance.sync_specfact_drift_gitlab',
    ]
    assert drift_sync['expected_exit_codes'] == [0, 1]
    assert '--changed-only' in legacy['command']


def test_stage_commands_full_uses_full_scope_legacy_marker_gate():
    commands = run_cutover_stage_rollout._stage_commands(fast=False)  # noqa: SLF001
    legacy = next(row for row in commands if row['label'] == 'legacy marker gate')
    legacy_selector = next(
        row for row in commands if row['label'] == 'legacy selector residue gate'
    )
    opaque_stage = next(row for row in commands if row['label'] == 'opaque stage marker gate')
    auto_blocks = next(row for row in commands if row['label'] == 'doc auto-block sync lane')
    assert '--full-scope' in legacy['command']
    assert '--exclude-tests' in legacy['command']
    assert legacy_selector['command'] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.checks.check_legacy_selector_residue',
    ]
    assert opaque_stage['command'] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.checks.check_opaque_stage_markers',
    ]
    assert auto_blocks['command'] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.maintenance.update_doc_auto_blocks',
    ]


def test_stage_status_reports_green_and_red():
    phases = run_cutover_stage_rollout._stage_status(  # noqa: SLF001
        [
            {'stage': 'baseline_alignment', 'ok': True},
            {'stage': 'baseline_alignment', 'ok': True},
            {'stage': 'provider_readiness', 'ok': False},
        ]
    )
    assert phases['baseline_alignment']['status'] == 'green'
    assert phases['baseline_alignment']['failed_steps'] == 0
    assert phases['provider_readiness']['status'] == 'red'
    assert phases['provider_readiness']['failed_steps'] == 1


def test_build_command_env_loads_env_file(tmp_path):
    env_file = tmp_path / 'rollout.env'
    env_file.write_text('UNIT_TEST_ROLLOUT_ENV=from-file\n', encoding='utf-8')
    env = run_cutover_stage_rollout._build_command_env(  # noqa: SLF001
        root=tmp_path,
        env_file=str(env_file),
        no_env_file=False,
    )
    assert env['UNIT_TEST_ROLLOUT_ENV'] == 'from-file'


def test_build_command_env_skips_env_file_when_disabled(tmp_path):
    env_file = tmp_path / 'rollout.env'
    env_file.write_text('UNIT_TEST_ROLLOUT_ENV=from-file\n', encoding='utf-8')
    previous = os.environ.get('UNIT_TEST_ROLLOUT_ENV')
    try:
        os.environ.pop('UNIT_TEST_ROLLOUT_ENV', None)
        env = run_cutover_stage_rollout._build_command_env(  # noqa: SLF001
            root=tmp_path,
            env_file=str(env_file),
            no_env_file=True,
        )
        assert 'UNIT_TEST_ROLLOUT_ENV' not in env
    finally:
        if previous is None:
            os.environ.pop('UNIT_TEST_ROLLOUT_ENV', None)
        else:
            os.environ['UNIT_TEST_ROLLOUT_ENV'] = previous
