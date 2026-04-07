"""Work-tracking focused tests for scripts.run.run_policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys

from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from scripts.run import run_policy
from scripts.run.policy import change_flags as policy_change_flags

# ============================================================================
# Helpers
# ============================================================================


def _policy_steps(*args, **kwargs):  # noqa: ANN202, ANN001
    kwargs.setdefault('env_get', run_policy.get_env)
    kwargs.setdefault('env_get_bool_fn', run_policy.get_env_bool)
    return run_policy.policy_step_builder._policy_steps(*args, **kwargs)


# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_enable_strict_work_tracking_readiness_flag(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = _policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
        True,
    )
    by_label = {step['label']: step for step in steps}
    lock_step = by_label['Check work-tracking control-plane lock']
    assert lock_step['command'] == [
        sys.executable,
        'scripts/checks/check_work_tracking_control_plane_lock.py',
        '--strict-readiness',
    ]
    provider_contract_step = by_label['Check work-tracking provider contract']
    assert provider_contract_step['command'] == [
        sys.executable,
        'scripts/checks/check_work_tracking_provider_contract.py',
    ]


def test_policy_steps_enable_dual_track_reconcile_step(tmp_path, monkeypatch):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy.policy_constants.POLICY_WORK_TRACKING_RECONCILE_SOURCE_ENV: 'gitlab',  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_RECONCILE_TARGET_ENV: 'youtrack',  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return default

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)

    steps = _policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    reconcile_step = by_label['Reconcile work-tracking dual-track state']
    assert reconcile_step['command'] == [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_dual_track_reconcile',
        '--source-provider',
        'gitlab',
        '--target-provider',
        'youtrack',
        '--output-json',
        'var/artifacts/work_tracking/dual_track_reconcile.policy.json',
        '--exit-on-drift',
    ]


def test_policy_steps_enable_work_tracking_stability_window_step(tmp_path, monkeypatch):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy.policy_constants.POLICY_WORK_TRACKING_RECONCILE_SOURCE_ENV: 'youtrack',  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_RECONCILE_TARGET_ENV: 'gitlab',  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_STABILITY_REQUIRED_RUNS_ENV: '7',  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_STABILITY_MAX_ALLOWED_DRIFT_ENV: '0',  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_STABILITY_DAILY_INDEX_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/daily_reconcile/switch_youtrack/index.ndjson'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_STABILITY_OUTPUT_JSON_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/stability_window/switch_youtrack/policy.json'
            ),
        }
        if name in mapping:
            return mapping[name]
        return default

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        mapping = {
            run_policy.policy_constants.POLICY_WORK_TRACKING_STABILITY_REQUIRE_OK_STATUS_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_STABILITY_RUN_DAILY_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_STABILITY_DAILY_EXIT_ON_DRIFT_ENV: False,  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)
    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)

    steps = _policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    stability_step = by_label['Check work-tracking stability window']
    assert stability_step['command'] == [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_stability_window',
        '--source-provider',
        'youtrack',
        '--target-provider',
        'gitlab',
        '--required-runs',
        '7',
        '--max-allowed-drift',
        '0',
        '--daily-index-file',
        'var/artifacts/work_tracking/daily_reconcile/switch_youtrack/index.ndjson',
        '--output-json',
        'var/artifacts/work_tracking/stability_window/switch_youtrack/policy.json',
        '--require-ok-status',
        '--skip-daily-reconcile',
        '--daily-allow-drift',
    ]


def test_policy_steps_enable_work_tracking_master_switch_drill_step(tmp_path, monkeypatch):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_ENV: 'youtrack',  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_ENV: 'gitlab',  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE_ENV: (  # noqa: SLF001
                '.config/env/tools/.env.switch.local'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/master_switch_drill/switch_youtrack.policy.json'
            ),
        }
        if name in mapping:
            return mapping[name]
        return default

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        mapping = {
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK_ENV: False,  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)
    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)

    steps = _policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    drill_step = by_label['Run work-tracking master-switch drill']
    assert drill_step['command'] == [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_drill',
        '--primary-provider',
        'youtrack',
        '--secondary-provider',
        'gitlab',
        '--no-env-file',
        '--no-mcp-auth-token-fallback',
        '--output-json',
        'var/artifacts/work_tracking/master_switch_drill/switch_youtrack.policy.json',
        '--allow-unready',
        '--allow-drift',
        '--fail-fast',
        '--run-cutover-dry-run',
    ]


def test_policy_steps_enable_work_tracking_master_switch_snapshot_step(tmp_path, monkeypatch):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_PRIMARY_ENV: (  # noqa: SLF001
                'youtrack'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_SECONDARY_ENV: (  # noqa: SLF001
                'gitlab'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV_FILE_ENV: (  # noqa: SLF001
                '.config/env/tools/.env.snapshot.local'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_ID_ENV: (  # noqa: SLF001
                'policy_20260319'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/master_switch_drill/runs/policy'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/master_switch_drill/archive/policy'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/master_switch_drill/latest.policy.snapshot.json'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_INDEX_FILE_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/master_switch_drill/index.policy.snapshot.ndjson'
            ),
        }
        if name in mapping:
            return mapping[name]
        return default

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        mapping = {
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK_ENV: False,  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)
    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)

    steps = _policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
        False,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    snapshot_step = by_label['Run work-tracking master-switch snapshot']
    assert snapshot_step['command'] == [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_snapshot',
        '--primary-provider',
        'youtrack',
        '--secondary-provider',
        'gitlab',
        '--no-env-file',
        '--no-mcp-auth-token-fallback',
        '--artifact-root',
        'var/artifacts/work_tracking/master_switch_drill/runs/policy',
        '--archive-dir',
        'var/artifacts/work_tracking/master_switch_drill/archive/policy',
        '--latest-output-json',
        'var/artifacts/work_tracking/master_switch_drill/latest.policy.snapshot.json',
        '--index-file',
        'var/artifacts/work_tracking/master_switch_drill/index.policy.snapshot.ndjson',
        '--run-id',
        'policy_20260319',
        '--allow-unready',
        '--allow-drift',
        '--fail-fast',
        '--run-cutover-dry-run',
    ]


def test_policy_steps_enable_work_tracking_ops_cycle_step(tmp_path, monkeypatch):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SOURCE_ENV: 'youtrack',  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_TARGET_ENV: 'gitlab',  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_ENV_FILE_ENV: (  # noqa: SLF001
                '.config/env/tools/.env.ops.local'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_OUTPUT_JSON_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/ops_cycle/latest.policy.json'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/ops_cycle/archive/policy'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_INDEX_FILE_ENV: (  # noqa: SLF001
                'var/artifacts/work_tracking/ops_cycle/index.policy.ndjson'
            ),
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRED_RUNS_ENV: '7',  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_MAX_ALLOWED_DRIFT_ENV: '1',  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return default

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        mapping = {
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_RUN_DAILY_RECONCILE_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_RUN_STABILITY_WINDOW_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_RUN_MASTER_SWITCH_SNAPSHOT_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_DAILY_EXIT_ON_DRIFT_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRE_OK_STATUS_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_REQUIRE_READY_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_ALLOW_DRIFT_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_CONTINUE_ON_FAILURE_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_CONTINUE_ON_FAILURE_ENV: False,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_NO_ENV_FILE_ENV: True,  # noqa: SLF001
            run_policy.policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_USE_MCP_AUTH_FALLBACK_ENV: False,  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)
    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)

    steps = _policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
        False,
        False,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    ops_step = by_label['Run work-tracking ops cycle']
    assert ops_step['command'] == [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_ops_cycle',
        '--source-provider',
        'youtrack',
        '--target-provider',
        'gitlab',
        '--stability-required-runs',
        '7',
        '--stability-max-allowed-drift',
        '1',
        '--no-env-file',
        '--no-mcp-auth-token-fallback',
        '--output-json',
        'var/artifacts/work_tracking/ops_cycle/latest.policy.json',
        '--archive-dir',
        'var/artifacts/work_tracking/ops_cycle/archive/policy',
        '--index-file',
        'var/artifacts/work_tracking/ops_cycle/index.policy.ndjson',
        '--skip-daily-reconcile',
        '--run-stability-window',
        '--run-master-switch-snapshot',
        '--daily-exit-on-drift',
        '--stability-allow-non-ok-status',
        '--snapshot-allow-unready',
        '--snapshot-exit-on-drift',
        '--snapshot-fail-fast',
        '--snapshot-run-cutover-dry-run',
        '--fail-fast',
    ]


def test_policy_steps_normalize_blank_work_tracking_env_file_to_canonical_default(
    tmp_path, monkeypatch
):
    changed_files = ['scripts/run/run_policy.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001

    def _fake_get_env(name, default=None):  # noqa: ANN001
        mapping = {
            run_policy.policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE_ENV: '   ',  # noqa: SLF001
        }
        if name in mapping:
            return mapping[name]
        return default

    monkeypatch.setattr(run_policy, 'get_env', _fake_get_env)

    steps = _policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    drill_step = by_label['Run work-tracking master-switch drill']
    assert drill_step['command'][:9] == [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_drill',
        '--primary-provider',
        run_policy.default_master_provider(),
        '--secondary-provider',
        run_policy.default_adapter_provider(run_policy.default_master_provider()),
        '--env-file',
        TOOLS_ENV_LOCAL_REL,
    ]


