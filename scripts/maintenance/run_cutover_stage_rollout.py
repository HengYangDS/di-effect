"""Execute semantic cutover stage lanes and emit a consolidated report."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_CUTOVER_STAGE_ROLLOUT_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import load_runtime_env
from di_effect_tooling.repo.env import resolve_tools_env_file
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_CUTOVER_STAGE_DIR,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_CUTOVER_STAGE_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_CUTOVER_STAGE_NDJSON,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_CUTOVER_STAGE_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_CUTOVER_STAGE_DIR,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_STABILITY_WINDOW_CUTOVER_STAGE_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.repo.work_tracking_policy import mcp_profile_for_provider
from di_effect_tooling.work_tracking.runtime_env import build_work_tracking_env_cli_args

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_RUN_CUTOVER_STAGE_ROLLOUT_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/cutover_stage_rollout.toml')
_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'automation', 'cutover_stage_rollout.toml')

_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)


def _optional_profile_text(value: object) -> Optional[str]:
    """Normalize one profile string field to ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


_DEFAULTS = SimpleNamespace(
    fast=bool(_PROFILE['defaults']['fast']),
    fail_fast=bool(_PROFILE['defaults']['fail_fast']),
    capture_checkpoints=bool(_PROFILE['defaults']['capture_checkpoints']),
    report_path=str(
        _PROFILE['defaults']['report_path'] or AUTONOMY_CUTOVER_STAGE_ROLLOUT_REPORT_JSON
    ),
    checkpoint_output_root=str(_PROFILE['defaults']['checkpoint_output_root']),
    env_file=_optional_profile_text(_PROFILE['defaults']['env_file']) or TOOLS_ENV_LOCAL_REL,
    no_env_file=bool(_PROFILE['defaults']['no_env_file']),
)
_STAGE_ORDER = (
    'baseline_alignment',
    'provider_readiness',
    'authority_lock',
    'runtime_enforcement',
    'docs_governance',
    'drift_control',
    'legacy_erasure',
    'operational_closeout',
)
_CUTOVER_STABILITY_WINDOW_ENV = 'DI_EFFECT_CUTOVER_STAGE_STABILITY_WINDOW'
_CUTOVER_STABILITY_REQUIRED_RUNS_ENV = 'DI_EFFECT_CUTOVER_STAGE_STABILITY_REQUIRED_RUNS'
_CUTOVER_STABILITY_MAX_ALLOWED_DRIFT_ENV = 'DI_EFFECT_CUTOVER_STAGE_STABILITY_MAX_ALLOWED_DRIFT'
_CUTOVER_STABILITY_REQUIRE_OK_STATUS_ENV = 'DI_EFFECT_CUTOVER_STAGE_STABILITY_REQUIRE_OK_STATUS'
_CUTOVER_STABILITY_RUN_DAILY_ENV = 'DI_EFFECT_CUTOVER_STAGE_STABILITY_RUN_DAILY'
_CUTOVER_STABILITY_DAILY_EXIT_ON_DRIFT_ENV = 'DI_EFFECT_CUTOVER_STAGE_STABILITY_DAILY_EXIT_ON_DRIFT'
_CUTOVER_STABILITY_DAILY_INDEX_ENV = 'DI_EFFECT_CUTOVER_STAGE_STABILITY_DAILY_INDEX'
_CUTOVER_STABILITY_OUTPUT_JSON_ENV = 'DI_EFFECT_CUTOVER_STAGE_STABILITY_OUTPUT_JSON'
_CUTOVER_MASTER_SWITCH_GATE_ENV = 'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH'
_CUTOVER_MASTER_SWITCH_PRIMARY_ENV = 'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_PRIMARY_PROVIDER'
_CUTOVER_MASTER_SWITCH_SECONDARY_ENV = 'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SECONDARY_PROVIDER'
_CUTOVER_MASTER_SWITCH_REQUIRE_READY_ENV = 'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_REQUIRE_READY'
_CUTOVER_MASTER_SWITCH_ALLOW_DRIFT_ENV = 'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_ALLOW_DRIFT'
_CUTOVER_MASTER_SWITCH_CONTINUE_ON_FAILURE_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_CONTINUE_ON_FAILURE'
)
_CUTOVER_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN'
)
_CUTOVER_MASTER_SWITCH_ENV_FILE_ENV = 'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_ENV_FILE'
_CUTOVER_MASTER_SWITCH_NO_ENV_FILE_ENV = 'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_NO_ENV_FILE'
_CUTOVER_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK'
)
_CUTOVER_MASTER_SWITCH_OUTPUT_JSON_ENV = 'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_OUTPUT_JSON'
_CUTOVER_MASTER_SWITCH_SNAPSHOT_GATE_ENV = 'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT'
_CUTOVER_MASTER_SWITCH_SNAPSHOT_PRIMARY_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_PRIMARY_PROVIDER'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_SECONDARY_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_SECONDARY_PROVIDER'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_ENV_FILE_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_ENV_FILE'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_RUN_ID_ENV = 'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_RUN_ID'
_CUTOVER_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON'
)
_CUTOVER_MASTER_SWITCH_SNAPSHOT_INDEX_FILE_ENV = (
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_INDEX_FILE'
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run semantic cutover rollout stages.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    fast: bool = typer.Option(
        _DEFAULTS.fast,
        '--fast',
        help='Use lightweight commands for heavy checks.',
    ),
    fail_fast: bool = typer.Option(
        _DEFAULTS.fail_fast,
        '--fail-fast/--keep-going',
        help='Stop after the first failed command.',
    ),
    capture_checkpoints: bool = typer.Option(
        _DEFAULTS.capture_checkpoints,
        '--capture-checkpoints/--no-capture-checkpoints',
        help='Write rollout checkpoint and handoff artifacts per stage.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Output JSON report path.',
    ),
    checkpoint_output_root: str = typer.Option(
        _DEFAULTS.checkpoint_output_root,
        '--checkpoint-output-root',
        help='Checkpoint output root passed to capture_rollout_checkpoint.',
    ),
    env_file: Optional[str] = typer.Option(
        _DEFAULTS.env_file,
        '--env-file',
        help='Env file to preload before stage commands.',
    ),
    no_env_file: bool = typer.Option(
        _DEFAULTS.no_env_file,
        '--no-env-file',
        help='Disable env-file preload for this rollout.',
    ),
    config_path: str = CONFIG_OPTION,
    config_section: str = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run semantic cutover rollout command sequence."""
    args = SimpleNamespace(
        fast=fast,
        fail_fast=fail_fast,
        capture_checkpoints=capture_checkpoints,
        report_path=report_path,
        checkpoint_output_root=checkpoint_output_root,
        env_file=env_file,
        no_env_file=no_env_file,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute rollout stages and write report."""
    root = repo_root()
    commands = _stage_commands(fast=bool(args.fast))
    records: List[Dict[str, object]] = []
    command_env = _build_command_env(
        root=root,
        env_file=args.env_file,
        no_env_file=bool(args.no_env_file),
    )

    for row in commands:
        stage = str(row['stage'])
        label = str(row['label'])
        command = list(row['command'])
        expected = [int(item) for item in list(row.get('expected_exit_codes', [0]))]
        emit_line('Running {0}: {1}'.format(stage, label))
        result = run_command(
            command,
            cwd=root,
            env=command_env,
            capture_output=True,
            check=False,
        )
        exit_code = int(result.returncode)
        ok = exit_code in expected
        records.append(
            {
                'stage': stage,
                'label': label,
                'command': command,
                'expected_exit_codes': expected,
                'exit_code': exit_code,
                'ok': ok,
                'stdout': str(result.stdout or ''),
                'stderr': str(result.stderr or ''),
            }
        )
        if not ok and bool(args.fail_fast):
            break

    stages = _stage_status(records)
    report_path = resolve_repo_path(root, str(args.report_path))
    payload = {
        'generated_at': _utc_now(),
        'ok': all(bool(item.get('ok')) for item in stages.values()),
        'fast': bool(args.fast),
        'fail_fast': bool(args.fail_fast),
        'stages': stages,
        'records': records,
    }
    _write_json(report_path, payload)

    checkpoint_failures: List[str] = []
    if bool(args.capture_checkpoints):
        checkpoint_failures = _capture_stage_checkpoints(
            root=root,
            stages=stages,
            records=records,
            report_path=report_path,
            output_root=str(args.checkpoint_output_root),
        )
        if checkpoint_failures:
            payload['checkpoint_failures'] = checkpoint_failures
            _write_json(report_path, payload)

    emit_line(
        'Cutover stage rollout finished: stages={0} failed_stages={1} report={2}'.format(
            len(stages),
            len([name for name, item in stages.items() if not bool(item.get('ok'))]),
            report_path,
        )
    )
    if checkpoint_failures:
        return 1
    return 0 if bool(payload.get('ok')) else 1


def _stage_commands(*, fast: bool) -> List[Dict[str, object]]:
    """Return semantic cutover stage command sequence."""
    python = sys.executable
    master_provider = default_master_provider()
    adapter_provider = default_adapter_provider(master_provider)
    mcp_profile = mcp_profile_for_provider(master_provider)
    provider_gate = [
        python,
        'scripts/run/run_work_tracking_provider.py',
        '--provider',
        master_provider,
        '--mcp-profile',
        mcp_profile,
        '--enforce-single-master',
        '--disallow-adapter-mode',
    ]
    if not fast:
        provider_gate.append('--require-ready')
    docs_governance_step: Dict[str, object] = {
        'stage': 'docs_governance',
        'label': 'docos rollout check lane',
        'command': [
            python,
            '-m',
            'scripts.run.run_docos_rollout',
            '--mode',
            'check',
            '--from',
            'baseline',
            '--to',
            'cleanup',
            '--continue-on-error',
        ],
    }
    if fast:
        docs_governance_step['expected_exit_codes'] = [0, 1]
    legacy_marker_step = [
        python,
        '-m',
        'scripts.checks.check_no_shims_or_deprecated',
        '--changed-only',
    ]
    if not fast:
        legacy_marker_step = [
            python,
            '-m',
            'scripts.checks.check_no_shims_or_deprecated',
            '--full-scope',
            '--exclude-tests',
        ]
    stability_gate_steps: List[Dict[str, object]] = []
    if _env_bool(_CUTOVER_STABILITY_WINDOW_ENV, default=False):
        stability_required_runs = _env_int(
            _CUTOVER_STABILITY_REQUIRED_RUNS_ENV,
            default=1,
            minimum=1,
        )
        stability_max_allowed_drift = _env_int(
            _CUTOVER_STABILITY_MAX_ALLOWED_DRIFT_ENV,
            default=0,
            minimum=0,
        )
        stability_daily_index = str(
            os.environ.get(
                _CUTOVER_STABILITY_DAILY_INDEX_ENV,
                WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON,
            )
            or WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON
        )
        stability_output_json = str(
            os.environ.get(
                _CUTOVER_STABILITY_OUTPUT_JSON_ENV,
                WORK_TRACKING_STABILITY_WINDOW_CUTOVER_STAGE_JSON,
            )
            or WORK_TRACKING_STABILITY_WINDOW_CUTOVER_STAGE_JSON
        )
        stability_command = [
            python,
            '-m',
            'scripts.run.run_work_tracking_stability_window',
            '--source-provider',
            master_provider,
            '--target-provider',
            adapter_provider,
            '--required-runs',
            str(stability_required_runs),
            '--max-allowed-drift',
            str(stability_max_allowed_drift),
            '--daily-index-file',
            stability_daily_index,
            '--output-json',
            stability_output_json,
        ]
        _append_env_toggle_flag(
            stability_command,
            env_name=_CUTOVER_STABILITY_REQUIRE_OK_STATUS_ENV,
            default=True,
            when_true='--require-ok-status',
            when_false='--allow-non-ok-status',
        )
        _append_env_toggle_flag(
            stability_command,
            env_name=_CUTOVER_STABILITY_RUN_DAILY_ENV,
            default=False,
            when_true='--run-daily-reconcile',
            when_false='--skip-daily-reconcile',
        )
        _append_env_toggle_flag(
            stability_command,
            env_name=_CUTOVER_STABILITY_DAILY_EXIT_ON_DRIFT_ENV,
            default=False,
            when_true='--daily-exit-on-drift',
            when_false='--daily-allow-drift',
        )
        stability_gate_steps.append(
            {
                'stage': 'operational_closeout',
                'label': 'stability-window gate',
                'command': stability_command,
            }
        )
    master_switch_gate_steps: List[Dict[str, object]] = []
    if _env_bool(_CUTOVER_MASTER_SWITCH_GATE_ENV, default=False):
        master_switch_primary = str(
            os.environ.get(_CUTOVER_MASTER_SWITCH_PRIMARY_ENV, master_provider) or master_provider
        )
        master_switch_secondary = str(
            os.environ.get(_CUTOVER_MASTER_SWITCH_SECONDARY_ENV, adapter_provider)
            or adapter_provider
        )
        master_switch_env_file = str(
            os.environ.get(
                _CUTOVER_MASTER_SWITCH_ENV_FILE_ENV,
                '',
            )
            or ''
        ).strip()
        master_switch_no_env_file = _env_bool(_CUTOVER_MASTER_SWITCH_NO_ENV_FILE_ENV, default=False)
        master_switch_use_mcp_auth_fallback = _env_bool(
            _CUTOVER_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK_ENV,
            default=True,
        )
        master_switch_output_json = str(
            os.environ.get(
                _CUTOVER_MASTER_SWITCH_OUTPUT_JSON_ENV,
                WORK_TRACKING_MASTER_SWITCH_DRILL_CUTOVER_STAGE_JSON,
            )
            or WORK_TRACKING_MASTER_SWITCH_DRILL_CUTOVER_STAGE_JSON
        )
        master_switch_command = [
            python,
            '-m',
            'scripts.run.run_work_tracking_master_switch_drill',
            '--primary-provider',
            master_switch_primary,
            '--secondary-provider',
            master_switch_secondary,
            *build_work_tracking_env_cli_args(
                env_file=master_switch_env_file,
                no_env_file=master_switch_no_env_file,
                use_mcp_auth_token_fallback=master_switch_use_mcp_auth_fallback,
            ),
            '--output-json',
            master_switch_output_json,
        ]
        _append_env_toggle_flag(
            master_switch_command,
            env_name=_CUTOVER_MASTER_SWITCH_REQUIRE_READY_ENV,
            default=True,
            when_true='--require-ready',
            when_false='--allow-unready',
        )
        _append_env_toggle_flag(
            master_switch_command,
            env_name=_CUTOVER_MASTER_SWITCH_ALLOW_DRIFT_ENV,
            default=False,
            when_true='--allow-drift',
            when_false='--exit-on-drift',
        )
        _append_env_toggle_flag(
            master_switch_command,
            env_name=_CUTOVER_MASTER_SWITCH_CONTINUE_ON_FAILURE_ENV,
            default=True,
            when_true='--continue-on-failure',
            when_false='--fail-fast',
        )
        _append_env_toggle_flag(
            master_switch_command,
            env_name=_CUTOVER_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN_ENV,
            default=False,
            when_true='--run-cutover-dry-run',
            when_false='--skip-cutover-dry-run',
        )
        master_switch_gate_steps.append(
            {
                'stage': 'operational_closeout',
                'label': 'master-switch drill gate',
                'command': master_switch_command,
            }
        )
    master_switch_snapshot_gate_steps: List[Dict[str, object]] = []
    if _env_bool(_CUTOVER_MASTER_SWITCH_SNAPSHOT_GATE_ENV, default=False):
        master_switch_snapshot_primary = str(
            os.environ.get(_CUTOVER_MASTER_SWITCH_SNAPSHOT_PRIMARY_ENV, master_provider)
            or master_provider
        )
        master_switch_snapshot_secondary = str(
            os.environ.get(_CUTOVER_MASTER_SWITCH_SNAPSHOT_SECONDARY_ENV, adapter_provider)
            or adapter_provider
        )
        master_switch_snapshot_env_file = str(
            os.environ.get(
                _CUTOVER_MASTER_SWITCH_SNAPSHOT_ENV_FILE_ENV,
                '',
            )
            or ''
        ).strip()
        master_switch_snapshot_no_env_file = _env_bool(
            _CUTOVER_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE_ENV,
            default=False,
        )
        master_switch_snapshot_use_mcp_auth_fallback = _env_bool(
            _CUTOVER_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK_ENV,
            default=True,
        )
        master_switch_snapshot_run_id = str(
            os.environ.get(_CUTOVER_MASTER_SWITCH_SNAPSHOT_RUN_ID_ENV, '') or ''
        ).strip()
        master_switch_snapshot_artifact_root = str(
            os.environ.get(
                _CUTOVER_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT_ENV,
                WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_CUTOVER_STAGE_DIR,
            )
            or WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_CUTOVER_STAGE_DIR
        )
        master_switch_snapshot_archive_dir = str(
            os.environ.get(
                _CUTOVER_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR_ENV,
                WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_CUTOVER_STAGE_DIR,
            )
            or WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_CUTOVER_STAGE_DIR
        )
        master_switch_snapshot_latest_output_json = str(
            os.environ.get(
                _CUTOVER_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON_ENV,
                WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_CUTOVER_STAGE_JSON,
            )
            or WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_CUTOVER_STAGE_JSON
        )
        master_switch_snapshot_index_file = str(
            os.environ.get(
                _CUTOVER_MASTER_SWITCH_SNAPSHOT_INDEX_FILE_ENV,
                WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_CUTOVER_STAGE_NDJSON,
            )
            or WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_CUTOVER_STAGE_NDJSON
        )
        master_switch_snapshot_command = [
            python,
            '-m',
            'scripts.run.run_work_tracking_master_switch_snapshot',
            '--primary-provider',
            master_switch_snapshot_primary,
            '--secondary-provider',
            master_switch_snapshot_secondary,
            *build_work_tracking_env_cli_args(
                env_file=master_switch_snapshot_env_file,
                no_env_file=master_switch_snapshot_no_env_file,
                use_mcp_auth_token_fallback=master_switch_snapshot_use_mcp_auth_fallback,
            ),
            '--artifact-root',
            master_switch_snapshot_artifact_root,
            '--archive-dir',
            master_switch_snapshot_archive_dir,
            '--latest-output-json',
            master_switch_snapshot_latest_output_json,
            '--index-file',
            master_switch_snapshot_index_file,
        ]
        if master_switch_snapshot_run_id:
            master_switch_snapshot_command.extend(['--run-id', master_switch_snapshot_run_id])
        _append_env_toggle_flag(
            master_switch_snapshot_command,
            env_name=_CUTOVER_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY_ENV,
            default=True,
            when_true='--require-ready',
            when_false='--allow-unready',
        )
        _append_env_toggle_flag(
            master_switch_snapshot_command,
            env_name=_CUTOVER_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT_ENV,
            default=False,
            when_true='--allow-drift',
            when_false='--exit-on-drift',
        )
        _append_env_toggle_flag(
            master_switch_snapshot_command,
            env_name=_CUTOVER_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE_ENV,
            default=True,
            when_true='--continue-on-failure',
            when_false='--fail-fast',
        )
        _append_env_toggle_flag(
            master_switch_snapshot_command,
            env_name=_CUTOVER_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV,
            default=False,
            when_true='--run-cutover-dry-run',
            when_false='--skip-cutover-dry-run',
        )
        master_switch_snapshot_gate_steps.append(
            {
                'stage': 'operational_closeout',
                'label': 'master-switch snapshot gate',
                'command': master_switch_snapshot_command,
            }
        )
    return [
        {
            'stage': 'baseline_alignment',
            'label': 'spec delta gate',
            'command': [python, '-m', 'scripts.checks.check_spec_deltas'],
        },
        {
            'stage': 'baseline_alignment',
            'label': 'docs fast gate',
            'command': [python, '-m', 'scripts.run.run_doc_checks_fast'],
        },
        {
            'stage': 'baseline_alignment',
            'label': 'compliance report',
            'command': [python, '-m', 'scripts.run.run_compliance_report'],
        },
        {
            'stage': 'provider_readiness',
            'label': 'provider boundary gate',
            'command': provider_gate,
        },
        {
            'stage': 'provider_readiness',
            'label': 'provider/adapter contract completeness gate',
            'command': [python, '-m', 'scripts.checks.check_work_tracking_provider_contract'],
        },
        {
            'stage': 'provider_readiness',
            'label': 'workspace bootstrap dry-run',
            'command': [
                python,
                'scripts/ops/bootstrap_agentic_team_workspace.py',
                '--mcp-profile',
                mcp_profile,
                '--work-provider',
                master_provider,
                '--allow-work-provider-unready',
                '--dry-run',
            ],
        },
        {
            'stage': 'authority_lock',
            'label': 'control-plane lock sentinel',
            'command': [python, 'scripts/checks/check_work_tracking_control_plane_lock.py'],
        },
        {
            'stage': 'authority_lock',
            'label': 'workflow summary contract sentinel',
            'command': [python, 'scripts/checks/check_agentic_workflow_summary_contract.py'],
        },
        {
            'stage': 'runtime_enforcement',
            'label': 'execution boundary policy check',
            'command': [python, 'scripts/checks/check_execution_boundary.py'],
        },
        {
            'stage': 'runtime_enforcement',
            'label': 'agentic toolchain runtime contract check',
            'command': [python, '-m', 'scripts.checks.check_agentic_toolchain_runtime'],
        },
        {
            'stage': 'runtime_enforcement',
            'label': 'host docker-gate rejection sentinel',
            'command': [python, '-m', 'scripts.run.run_ci_pipeline', '--mode', 'fast'],
            'expected_exit_codes': [1],
        },
        docs_governance_step,
        {
            'stage': 'docs_governance',
            'label': 'policy inventory lane',
            'command': [python, '-m', 'scripts.run.run_policy', '--list', '--json'],
        },
        {
            'stage': 'drift_control',
            'label': 'pipeline contract gate',
            'command': [python, '-m', 'scripts.checks.check_pipeline_specs'],
        },
        {
            'stage': 'drift_control',
            'label': 'policy ssot guard gate',
            'command': [python, '-m', 'scripts.checks.check_policy_ssot_guard'],
        },
        {
            'stage': 'legacy_erasure',
            'label': 'legacy marker gate',
            'command': legacy_marker_step,
        },
        {
            'stage': 'legacy_erasure',
            'label': 'active-scope legacy term gate',
            'command': [python, '-m', 'scripts.checks.check_active_legacy_terms'],
        },
        {
            'stage': 'legacy_erasure',
            'label': 'legacy selector residue gate',
            'command': [python, '-m', 'scripts.checks.check_legacy_selector_residue'],
        },
        {
            'stage': 'legacy_erasure',
            'label': 'opaque stage marker gate',
            'command': [python, '-m', 'scripts.checks.check_opaque_stage_markers'],
        },
        {
            'stage': 'legacy_erasure',
            'label': 'tracked backup residue gate',
            'command': [python, '-m', 'scripts.checks.check_no_backup_artifacts'],
        },
        {
            'stage': 'operational_closeout',
            'label': 'policy inventory snapshot',
            'command': [python, '-m', 'scripts.run.run_policy', '--list', '--json'],
        },
        *stability_gate_steps,
        *master_switch_gate_steps,
        *master_switch_snapshot_gate_steps,
        {
            'stage': 'operational_closeout',
            'label': 'doc auto-block sync lane',
            'command': [python, '-m', 'scripts.maintenance.update_doc_auto_blocks'],
        },
        {
            'stage': 'operational_closeout',
            'label': 'docs fast lane',
            'command': [python, '-m', 'scripts.run.run_doc_checks_fast'],
        },
    ]


def _env_bool(name: str, *, default: bool = False) -> bool:
    """Parse one bool-like environment variable.

    Args:
        name (str): Environment variable name.
        default (bool): Fallback value.

    Returns:
        bool: Parsed boolean value.
    """
    raw = str(os.environ.get(name, '') or '').strip().lower()
    if not raw:
        return bool(default)
    if raw in {'1', 'true', 'yes', 'on'}:
        return True
    if raw in {'0', 'false', 'no', 'off'}:
        return False
    return bool(default)


def _env_int(name: str, *, default: int, minimum: int = 0) -> int:
    """Parse one integer environment variable with lower-bound clamp.

    Args:
        name (str): Environment variable name.
        default (int): Fallback value.
        minimum (int): Minimum accepted value.

    Returns:
        int: Parsed integer value.
    """
    raw = str(os.environ.get(name, str(default)) or '').strip()
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = int(default)
    return value if value >= int(minimum) else int(minimum)


def _append_env_toggle_flag(
    command: List[str],
    *,
    env_name: str,
    default: bool,
    when_true: str,
    when_false: Optional[str] = None,
) -> None:
    """Append one of two CLI flags based on a boolean environment toggle."""
    enabled = _env_bool(env_name, default=default)
    if enabled:
        command.append(when_true)
        return
    if when_false:
        command.append(when_false)


def _stage_status(records: Sequence[Dict[str, object]]) -> Dict[str, Dict[str, object]]:
    """Build per-stage status payload from command records."""
    stages: Dict[str, Dict[str, object]] = {}
    for stage in _STAGE_ORDER:
        stage_rows = [row for row in records if str(row.get('stage')) == stage]
        if not stage_rows:
            continue
        ok = all(bool(row.get('ok')) for row in stage_rows)
        stages[stage] = {
            'ok': ok,
            'status': 'green' if ok else 'red',
            'steps': len(stage_rows),
            'failed_steps': len([row for row in stage_rows if not bool(row.get('ok'))]),
        }
    return stages


def _capture_stage_checkpoints(
    *,
    root: Path,
    stages: Dict[str, Dict[str, object]],
    records: Sequence[Dict[str, object]],
    report_path: Path,
    output_root: str,
) -> List[str]:
    """Capture checkpoint/handoff per executed stage."""
    failures: List[str] = []
    ordered = [stage for stage in _STAGE_ORDER if stage in stages]
    report_ref = report_path.relative_to(root).as_posix()
    for index, stage in enumerate(ordered):
        stage_payload = stages[stage]
        ok = bool(stage_payload.get('ok'))
        status = 'green' if ok else 'red'
        stage_rows = [row for row in records if str(row.get('stage')) == stage]
        failed_rows = [row for row in stage_rows if not bool(row.get('ok'))]
        next_stage = ordered[index + 1] if index + 1 < len(ordered) else ''
        if ok and next_stage:
            next_action = f'advance to {next_stage}'
        elif ok:
            next_action = 'cutover stage rollout complete'
        else:
            next_action = f'fix {stage} failures and rerun {stage}'
        command = [
            sys.executable,
            'scripts/ops/capture_rollout_checkpoint.py',
            '--stage',
            stage,
            '--status',
            status,
            '--next-action',
            next_action,
            '--evidence-ref',
            report_ref,
            '--spec-ref',
            'docs/planning/cutover/co-005-unattended-execution-full-roadmap.md',
            '--spec-ref',
            'docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md',
            '--work-item',
            'cutover:{0}'.format(stage),
            '--output-root',
            output_root,
            '--handoff-last-step',
            _handoff_last_step(stage=stage, ok=ok, failed_rows=failed_rows),
            '--handoff-rollback-hint',
            _rollback_hint(stage=stage),
            '--recovery-command',
            _recovery_command_for_stage(stage=stage),
            '--recovery-command',
            _rerun_failed_stage_command(report_ref=report_ref),
        ]
        for row in failed_rows:
            command.extend(
                [
                    '--blocked',
                    _blocked_reason_from_row(row),
                    '--recovery-command',
                    _format_command(row.get('command')),
                ]
            )
        result = run_command(command, cwd=root, check=False, capture_output=True)
        if int(result.returncode) != 0:
            failures.append(f'{stage}: checkpoint capture failed (exit={result.returncode})')
    return failures


def _handoff_last_step(
    *,
    stage: str,
    ok: bool,
    failed_rows: Sequence[Dict[str, object]],
) -> str:
    """Build a stage-specific last-step message for handoff markdown."""
    if ok:
        return '{0} completed with status green'.format(stage)
    if failed_rows:
        labels = [str(row.get('label') or '').strip() for row in failed_rows]
        trimmed = [label for label in labels if label]
        if trimmed:
            return '{0} failed at: {1}'.format(stage, ', '.join(trimmed))
    return '{0} completed with status red'.format(stage)


def _rollback_hint(stage: str) -> str:
    """Return rollback hint scoped by stage."""
    hints: Dict[str, str] = {
        'baseline_alignment': 'Restore previous checkpoint and rerun baseline_alignment before continuing.',
        'provider_readiness': 'Fix provider readiness blockers, then rerun provider_readiness with strict readiness enabled.',
        'authority_lock': 'Re-apply single-master lock checks and rerun authority_lock.',
        'runtime_enforcement': 'Re-enable runtime provider constraints and rerun runtime_enforcement.',
        'docs_governance': 'Sync doc auto blocks/toctree, then rerun docs_governance.',
        'drift_control': 'Resolve provider drift deltas and rerun drift_control.',
        'legacy_erasure': 'Clear legacy marker regressions and rerun legacy_erasure.',
        'operational_closeout': 'Run closeout gates again after upstream stage fixes.',
    }
    return hints.get(stage, 'Restore previous checkpoint and rerun {0}.'.format(stage))


def _recovery_command_for_stage(*, stage: str) -> str:
    """Return one recovery command tailored for the failed stage."""
    commands: Dict[str, str] = {
        'baseline_alignment': 'python -m scripts.run.run_doc_checks_fast',
        'provider_readiness': 'python -m scripts.run.run_work_tracking_provider --require-ready',
        'authority_lock': 'python -m scripts.checks.check_work_tracking_control_plane_lock --strict-readiness',
        'runtime_enforcement': 'python -m scripts.run.run_policy --mode fast --changed-only',
        'docs_governance': 'python -m scripts.run.run_doc_checks_fast',
        'drift_control': 'python -m scripts.run.run_work_tracking_dual_track_reconcile --allow-drift',
        'legacy_erasure': 'python -m scripts.checks.check_active_legacy_terms',
        'operational_closeout': 'python -m scripts.maintenance.run_cutover_stage_rollout --fast --keep-going --capture-checkpoints',
    }
    return commands.get(stage, 'python -m scripts.run.run_policy --mode fast --changed-only')


def _rerun_failed_stage_command(*, report_ref: str) -> str:
    """Build rerun command for one stage-focused troubleshooting loop."""
    return (
        'python -m scripts.maintenance.run_cutover_stage_rollout --fast '
        '--keep-going --capture-checkpoints --report-path {0} --fail-fast'
    ).format(report_ref)


def _blocked_reason_from_row(row: Dict[str, object]) -> str:
    """Build blocked reason text from one failed command row."""
    label = str(row.get('label') or 'unknown-step').strip()
    exit_code = int(row.get('exit_code') or 0)
    expected = row.get('expected_exit_codes')
    expected_text = str(expected if isinstance(expected, list) else [0])
    return '{0} failed (exit={1}, expected={2})'.format(label, exit_code, expected_text)


def _format_command(raw: object) -> str:
    """Render one command list into shell-friendly text."""
    if not isinstance(raw, list):
        return ''
    parts: List[str] = []
    for token in raw:
        text = str(token or '').strip()
        if not text:
            continue
        if ' ' in text or '\t' in text:
            parts.append('"{}"'.format(text.replace('"', '\\"')))
        else:
            parts.append(text)
    return ' '.join(parts)


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _build_command_env(
    *,
    root: Path,
    env_file: Optional[str],
    no_env_file: bool,
) -> Dict[str, str]:
    """Build process environment for rollout commands from tools env SSOT."""
    try:
        merged, _ = load_runtime_env(
            root=root,
            base_env=os.environ,
            env_file=env_file,
            no_env_file=no_env_file,
            default_env_file=TOOLS_ENV_LOCAL_REL,
            resolver=resolve_tools_env_file,
        )
    except OSError:
        merged, _ = load_runtime_env(
            root=root,
            base_env=os.environ,
            no_env_file=True,
            resolver=resolve_tools_env_file,
        )
    return merged


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
