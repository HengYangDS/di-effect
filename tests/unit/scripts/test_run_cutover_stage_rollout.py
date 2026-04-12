"""Tests for scripts.maintenance.run_cutover_stage_rollout."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import os
from types import SimpleNamespace

from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from scripts.maintenance import run_cutover_stage_rollout
from tests._toml import write_toml_mapping_text_file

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
    assert '--changed-only' in legacy['command']


def test_stage_commands_gitlab_master_uses_agentic_team_gitlab_profile(monkeypatch):
    monkeypatch.setattr(run_cutover_stage_rollout, 'default_master_provider', lambda: 'gitlab')
    commands = run_cutover_stage_rollout._stage_commands(fast=True)  # noqa: SLF001
    provider = next(row for row in commands if row['label'] == 'provider boundary gate')
    bootstrap = next(row for row in commands if row['label'] == 'workspace bootstrap dry-run')
    assert '--mcp-profile' in provider['command']
    assert 'agentic-team-gitlab' in provider['command']
    assert '--mcp-profile' in bootstrap['command']
    assert 'agentic-team-gitlab' in bootstrap['command']


def test_stage_commands_full_uses_full_scope_legacy_marker_gate():
    commands = run_cutover_stage_rollout._stage_commands(fast=False)  # noqa: SLF001
    legacy = next(row for row in commands if row['label'] == 'legacy marker gate')
    active_legacy_terms = next(
        row for row in commands if row['label'] == 'active-scope legacy term gate'
    )
    legacy_selector = next(
        row for row in commands if row['label'] == 'legacy selector residue gate'
    )
    opaque_stage = next(row for row in commands if row['label'] == 'opaque stage marker gate')
    auto_blocks = next(row for row in commands if row['label'] == 'doc auto-block sync lane')
    assert '--full-scope' in legacy['command']
    assert '--exclude-tests' in legacy['command']
    assert active_legacy_terms['command'] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.checks.check_active_legacy_terms',
    ]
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


def test_stage_commands_default_excludes_stability_window_gate(monkeypatch):
    monkeypatch.delenv('DI_EFFECT_CUTOVER_STAGE_STABILITY_WINDOW', raising=False)
    commands = run_cutover_stage_rollout._stage_commands(fast=False)  # noqa: SLF001
    labels = {str(row['label']) for row in commands}
    assert 'stability-window gate' not in labels


def test_stage_commands_default_excludes_master_switch_gate(monkeypatch):
    monkeypatch.delenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH', raising=False)
    commands = run_cutover_stage_rollout._stage_commands(fast=False)  # noqa: SLF001
    labels = {str(row['label']) for row in commands}
    assert 'master-switch drill gate' not in labels


def test_stage_commands_include_stability_window_gate_when_enabled(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_STABILITY_WINDOW', 'true')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_STABILITY_REQUIRED_RUNS', '7')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_STABILITY_MAX_ALLOWED_DRIFT', '0')
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_STABILITY_DAILY_INDEX',
        'var/artifacts/work_tracking/daily_reconcile/switch_youtrack/index.jsonl',
    )
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_STABILITY_OUTPUT_JSON',
        'var/artifacts/work_tracking/stability_window/switch_youtrack/cutover_stage.json',
    )
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_STABILITY_REQUIRE_OK_STATUS', 'true')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_STABILITY_RUN_DAILY', 'false')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_STABILITY_DAILY_EXIT_ON_DRIFT', 'false')

    commands = run_cutover_stage_rollout._stage_commands(fast=False)  # noqa: SLF001
    stability = next(row for row in commands if row['label'] == 'stability-window gate')
    assert stability['stage'] == 'operational_closeout'
    assert stability['command'] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_stability_window',
        '--source-provider',
        run_cutover_stage_rollout.default_master_provider(),
        '--target-provider',
        run_cutover_stage_rollout.default_adapter_provider(  # noqa: SLF001
            run_cutover_stage_rollout.default_master_provider()
        ),
        '--required-runs',
        '7',
        '--max-allowed-drift',
        '0',
        '--daily-index-file',
        'var/artifacts/work_tracking/daily_reconcile/switch_youtrack/index.jsonl',
        '--output-json',
        'var/artifacts/work_tracking/stability_window/switch_youtrack/cutover_stage.json',
        '--require-ok-status',
        '--skip-daily-reconcile',
        '--daily-allow-drift',
    ]


def test_stage_commands_include_master_switch_gate_when_enabled(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH', 'true')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_PRIMARY_PROVIDER', 'youtrack')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SECONDARY_PROVIDER', 'gitlab')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_REQUIRE_READY', 'true')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_ALLOW_DRIFT', 'true')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_CONTINUE_ON_FAILURE', 'true')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN', 'false')
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_ENV_FILE',
        '.config/env/tools/.env.tools.local',
    )
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_NO_ENV_FILE', 'false')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK', 'true')
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_OUTPUT_JSON',
        'var/artifacts/work_tracking/master_switch_drill/switch_youtrack/cutover_stage.json',
    )

    commands = run_cutover_stage_rollout._stage_commands(fast=False)  # noqa: SLF001
    master_switch = next(row for row in commands if row['label'] == 'master-switch drill gate')
    assert master_switch['stage'] == 'operational_closeout'
    assert master_switch['command'] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_drill',
        '--primary-provider',
        'youtrack',
        '--secondary-provider',
        'gitlab',
        '--env-file',
        '.config/env/tools/.env.tools.local',
        '--use-mcp-auth-token-fallback',
        '--output-json',
        'var/artifacts/work_tracking/master_switch_drill/switch_youtrack/cutover_stage.json',
        '--require-ready',
        '--allow-drift',
        '--continue-on-failure',
        '--skip-cutover-dry-run',
    ]


def test_stage_commands_normalize_blank_master_switch_env_file_to_canonical_default(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH', 'true')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_ENV_FILE', '   ')
    monkeypatch.delenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_NO_ENV_FILE', raising=False)
    monkeypatch.delenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK',
        raising=False,
    )

    commands = run_cutover_stage_rollout._stage_commands(fast=False)  # noqa: SLF001
    master_switch = next(row for row in commands if row['label'] == 'master-switch drill gate')
    assert master_switch['command'][:9] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_drill',
        '--primary-provider',
        run_cutover_stage_rollout.default_master_provider(),
        '--secondary-provider',
        run_cutover_stage_rollout.default_adapter_provider(
            run_cutover_stage_rollout.default_master_provider()
        ),
        '--env-file',
        TOOLS_ENV_LOCAL_REL,
    ]


def test_stage_commands_default_excludes_master_switch_snapshot_gate(monkeypatch):
    monkeypatch.delenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT', raising=False)
    commands = run_cutover_stage_rollout._stage_commands(fast=False)  # noqa: SLF001
    labels = {str(row['label']) for row in commands}
    assert 'master-switch snapshot gate' not in labels


def test_stage_commands_include_master_switch_snapshot_gate_when_enabled(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT', 'true')
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_PRIMARY_PROVIDER', 'youtrack'
    )
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_SECONDARY_PROVIDER', 'gitlab'
    )
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY', 'true')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT', 'true')
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE', 'true')
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN',
        'false',
    )
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_ENV_FILE',
        '.config/env/tools/.env.tools.local',
    )
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE', 'false')
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK',
        'true',
    )
    monkeypatch.setenv('DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_RUN_ID', 'cutover_stage')
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT',
        'var/artifacts/work_tracking/master_switch_drill/runs/cutover_stage',
    )
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR',
        'var/artifacts/work_tracking/master_switch_drill/archive/cutover_stage',
    )
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON',
        'var/artifacts/work_tracking/master_switch_drill/latest.cutover_stage.json',
    )
    monkeypatch.setenv(
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_INDEX_FILE',
        'var/artifacts/work_tracking/master_switch_drill/index.cutover_stage.jsonl',
    )

    commands = run_cutover_stage_rollout._stage_commands(fast=False)  # noqa: SLF001
    snapshot = next(row for row in commands if row['label'] == 'master-switch snapshot gate')
    assert snapshot['stage'] == 'operational_closeout'
    assert snapshot['command'] == [
        run_cutover_stage_rollout.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_snapshot',
        '--primary-provider',
        'youtrack',
        '--secondary-provider',
        'gitlab',
        '--env-file',
        '.config/env/tools/.env.tools.local',
        '--use-mcp-auth-token-fallback',
        '--artifact-root',
        'var/artifacts/work_tracking/master_switch_drill/runs/cutover_stage',
        '--archive-dir',
        'var/artifacts/work_tracking/master_switch_drill/archive/cutover_stage',
        '--latest-output-json',
        'var/artifacts/work_tracking/master_switch_drill/latest.cutover_stage.json',
        '--index-file',
        'var/artifacts/work_tracking/master_switch_drill/index.cutover_stage.jsonl',
        '--run-id',
        'cutover_stage',
        '--require-ready',
        '--allow-drift',
        '--continue-on-failure',
        '--skip-cutover-dry-run',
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


def test_build_command_env_falls_back_to_tools_example_when_local_missing(tmp_path):
    tools_env_dir = tmp_path / '.config' / 'env' / 'tools'
    tools_env_dir.mkdir(parents=True, exist_ok=True)
    (tools_env_dir / '.env.tools.example').write_text(
        'UNIT_TEST_ROLLOUT_ENV=from-example\n',
        encoding='utf-8',
    )

    env = run_cutover_stage_rollout._build_command_env(  # noqa: SLF001
        root=tmp_path,
        env_file=run_cutover_stage_rollout._DEFAULTS.env_file,
        no_env_file=False,
    )

    assert env['UNIT_TEST_ROLLOUT_ENV'] == 'from-example'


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


def test_capture_stage_checkpoints_includes_blockers_and_recovery_commands(tmp_path, monkeypatch):
    report_path = tmp_path / 'var/artifacts/autonomy/cutover_stage_rollout_report.test.json'
    captured = []

    def _fake_run_command(command, *, cwd, check, capture_output):  # noqa: ANN001
        _ = (cwd, check, capture_output)
        captured.append(list(command))
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(run_cutover_stage_rollout, 'run_command', _fake_run_command)
    failures = run_cutover_stage_rollout._capture_stage_checkpoints(  # noqa: SLF001
        root=tmp_path,
        stages={'baseline_alignment': {'ok': False}},
        records=[
            {
                'stage': 'baseline_alignment',
                'label': 'doc checks',
                'ok': False,
                'command': ['python', '-m', 'scripts.run.run_doc_checks_fast'],
                'exit_code': 1,
                'expected_exit_codes': [0],
            }
        ],
        report_path=report_path,
        output_root='var/evidence/rollout',
    )

    assert failures == []
    assert len(captured) == 1
    command = captured[0]
    assert '--blocked' in command
    assert any('doc checks failed' in token for token in command)
    assert '--recovery-command' in command
    assert any('run_doc_checks_fast' in token for token in command)


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'cutover_stage_rollout.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'fast = true',
                'fail_fast = false',
                'capture_checkpoints = false',
                'report_path = "var/artifacts/autonomy/custom/cutover_stage_rollout.json"',
                'checkpoint_output_root = "var/evidence/custom-rollout"',
                'env_file = ".config/env/tools/.env.tools.local"',
                'no_env_file = true',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_RUN_CUTOVER_STAGE_ROLLOUT_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(run_cutover_stage_rollout)
    try:
        assert reloaded._DEFAULTS.fast is True  # noqa: SLF001
        assert reloaded._DEFAULTS.fail_fast is False  # noqa: SLF001
        assert reloaded._DEFAULTS.capture_checkpoints is False  # noqa: SLF001
        assert reloaded._DEFAULTS.report_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom/cutover_stage_rollout.json'
        )
        assert reloaded._DEFAULTS.checkpoint_output_root == 'var/evidence/custom-rollout'  # noqa: SLF001
        assert reloaded._DEFAULTS.env_file == '.config/env/tools/.env.tools.local'  # noqa: SLF001
        assert reloaded._DEFAULTS.no_env_file is True  # noqa: SLF001
    finally:
        monkeypatch.delenv('DI_EFFECT_RUN_CUTOVER_STAGE_ROLLOUT_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
