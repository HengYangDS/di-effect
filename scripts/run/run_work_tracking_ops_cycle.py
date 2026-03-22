#!/usr/bin/env python
"""Run one unified work-tracking operations cycle and archive evidence."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_DUAL_TRACK_RECONCILE_DAILY_JSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_OPS_CYCLE_NDJSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_NDJSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_OPS_CYCLE_JSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_JSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_OPS_CYCLE_INDEX_NDJSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_OPS_CYCLE_LATEST_JSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_RECONCILE_DAILY_DIR
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_STABILITY_WINDOW_ARCHIVE_DIR
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_STABILITY_WINDOW_INDEX_NDJSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_STABILITY_WINDOW_LATEST_OPS_CYCLE_JSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_STABILITY_WINDOW_LATEST_JSON
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.repo.work_tracking_policy import mcp_profile_for_provider
from scripts.run import run_work_tracking_daily_reconcile as daily_reconcile
from scripts.run import run_work_tracking_master_switch_snapshot as master_switch_snapshot
from scripts.run import run_work_tracking_stability_window as stability_window

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_SOURCE_PROVIDER = default_master_provider()
DEFAULT_TARGET_PROVIDER = default_adapter_provider(DEFAULT_SOURCE_PROVIDER)

DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_OUTPUT_JSON = WORK_TRACKING_OPS_CYCLE_LATEST_JSON
DEFAULT_ARCHIVE_DIR = WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR
DEFAULT_INDEX_FILE = WORK_TRACKING_OPS_CYCLE_INDEX_NDJSON

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run one unified work-tracking operations cycle.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    source_provider: str = typer.Option(
        DEFAULT_SOURCE_PROVIDER,
        '--source-provider',
        help='Source provider (usually single-master).',
    ),
    target_provider: str = typer.Option(
        DEFAULT_TARGET_PROVIDER,
        '--target-provider',
        help='Target provider (usually adapter mirror).',
    ),
    run_daily_reconcile: bool = typer.Option(
        True,
        '--run-daily-reconcile/--skip-daily-reconcile',
        help='Run daily reconcile snapshot step.',
    ),
    run_stability_window: bool = typer.Option(
        True,
        '--run-stability-window/--skip-stability-window',
        help='Run stability-window gate step.',
    ),
    run_master_switch_snapshot: bool = typer.Option(
        False,
        '--run-master-switch-snapshot/--skip-master-switch-snapshot',
        help='Run master-switch snapshot step.',
    ),
    daily_exit_on_drift: bool = typer.Option(
        False,
        '--daily-exit-on-drift/--daily-allow-drift',
        help='Enable exit-on-drift for daily reconcile step.',
    ),
    stability_required_runs: int = typer.Option(
        5,
        '--stability-required-runs',
        min=1,
        help='Required recent runs for stability window.',
    ),
    stability_max_allowed_drift: int = typer.Option(
        0,
        '--stability-max-allowed-drift',
        min=0,
        help='Maximum allowed drift in stability window.',
    ),
    stability_require_ok_status: bool = typer.Option(
        True,
        '--stability-require-ok-status/--stability-allow-non-ok-status',
        help='Require status=ok in evaluated stability rows.',
    ),
    snapshot_primary_provider: str = typer.Option(
        '',
        '--snapshot-primary-provider',
        help='Primary provider override for snapshot step.',
    ),
    snapshot_secondary_provider: str = typer.Option(
        '',
        '--snapshot-secondary-provider',
        help='Secondary provider override for snapshot step.',
    ),
    snapshot_require_ready: bool = typer.Option(
        True,
        '--snapshot-require-ready/--snapshot-allow-unready',
        help='Require provider readiness in snapshot step.',
    ),
    snapshot_allow_drift: bool = typer.Option(
        True,
        '--snapshot-allow-drift/--snapshot-exit-on-drift',
        help='Allow reconcile drift in snapshot step.',
    ),
    snapshot_continue_on_failure: bool = typer.Option(
        True,
        '--snapshot-continue-on-failure/--snapshot-fail-fast',
        help='Continue drill sub-steps after failures in snapshot step.',
    ),
    snapshot_run_cutover_dry_run: bool = typer.Option(
        False,
        '--snapshot-run-cutover-dry-run/--snapshot-skip-cutover-dry-run',
        help='Run cutover bundle inside snapshot drill step.',
    ),
    continue_on_failure: bool = typer.Option(
        True,
        '--continue-on-failure/--fail-fast',
        help='Continue remaining cycle steps when one step fails.',
    ),
    env_file: str = typer.Option(
        DEFAULT_ENV_FILE,
        '--env-file',
        help='Dotenv file path for provider env overlay.',
    ),
    no_env_file: bool = typer.Option(
        False,
        '--no-env-file',
        help='Skip dotenv overlay and use process env only.',
    ),
    use_mcp_auth_token_fallback: bool = typer.Option(
        True,
        '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
        help='Fill missing DI_EFFECT_YOUTRACK_TOKEN from YOUTRACK_MCP_AUTH_HEADER.',
    ),
    run_id: Optional[str] = typer.Option(
        None,
        '--run-id',
        help='Optional run id override (default: UTC timestamp).',
    ),
    output_json: str = typer.Option(
        DEFAULT_OUTPUT_JSON,
        '--output-json',
        help='Stable latest ops-cycle report path.',
    ),
    archive_dir: str = typer.Option(
        DEFAULT_ARCHIVE_DIR,
        '--archive-dir',
        help='Archive directory for timestamped ops-cycle reports.',
    ),
    index_file: str = typer.Option(
        DEFAULT_INDEX_FILE,
        '--index-file',
        help='Append-only NDJSON index path for ops-cycle reports.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run one ops cycle and archive summary report."""
    args = SimpleNamespace(
        source_provider=source_provider,
        target_provider=target_provider,
        run_daily_reconcile=run_daily_reconcile,
        run_stability_window=run_stability_window,
        run_master_switch_snapshot=run_master_switch_snapshot,
        daily_exit_on_drift=daily_exit_on_drift,
        stability_required_runs=stability_required_runs,
        stability_max_allowed_drift=stability_max_allowed_drift,
        stability_require_ok_status=stability_require_ok_status,
        snapshot_primary_provider=snapshot_primary_provider,
        snapshot_secondary_provider=snapshot_secondary_provider,
        snapshot_require_ready=snapshot_require_ready,
        snapshot_allow_drift=snapshot_allow_drift,
        snapshot_continue_on_failure=snapshot_continue_on_failure,
        snapshot_run_cutover_dry_run=snapshot_run_cutover_dry_run,
        continue_on_failure=continue_on_failure,
        env_file=env_file,
        no_env_file=no_env_file,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
        run_id=run_id,
        output_json=output_json,
        archive_dir=archive_dir,
        index_file=index_file,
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
    """Execute ops cycle and persist summary artifacts."""
    root = repo_root()
    run_id = _safe_id(str(getattr(args, 'run_id', '') or '').strip() or _utc_stamp())
    output_path = root / str(args.output_json)
    archive_dir = root / str(args.archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / 'ops_cycle.{0}.json'.format(run_id)

    steps: List[Dict[str, object]] = []
    source_provider = str(args.source_provider)
    target_provider = str(args.target_provider)
    env_file = str(args.env_file)
    no_env_file = bool(args.no_env_file)
    use_mcp_auth_token_fallback = bool(args.use_mcp_auth_token_fallback)

    if bool(args.run_daily_reconcile):
        daily_exit = daily_reconcile._run(  # noqa: SLF001
            SimpleNamespace(
                source_provider=source_provider,
                target_provider=target_provider,
                max_diffs=200,
                exit_on_drift=bool(args.daily_exit_on_drift),
                env_file=env_file,
                no_env_file=no_env_file,
                use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
                run_id=run_id,
                archive_dir=WORK_TRACKING_RECONCILE_DAILY_DIR,
                latest_output_json=WORK_TRACKING_DUAL_TRACK_RECONCILE_DAILY_JSON,
                index_file=WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON,
            )
        )
        steps.append(
            {
                'name': 'daily_reconcile',
                'exit_code': int(daily_exit),
                'ok': int(daily_exit) == 0,
            }
        )
        if int(daily_exit) != 0 and not bool(args.continue_on_failure):
            return _finalize(
                root=root,
                run_id=run_id,
                args=args,
                steps=steps,
                output_path=output_path,
                archive_path=archive_path,
            )

    if bool(args.run_stability_window):
        stability_exit = stability_window._run(  # noqa: SLF001
            SimpleNamespace(
                source_provider=source_provider,
                target_provider=target_provider,
                required_runs=int(args.stability_required_runs),
                max_allowed_drift=int(args.stability_max_allowed_drift),
                require_ok_status=bool(args.stability_require_ok_status),
                run_daily_reconcile=False,
                daily_exit_on_drift=False,
                max_diffs=200,
                env_file=env_file,
                no_env_file=no_env_file,
                use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
                run_id=run_id,
                daily_index_file=WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON,
                daily_archive_dir=WORK_TRACKING_RECONCILE_DAILY_DIR,
                daily_latest_output_json=WORK_TRACKING_DUAL_TRACK_RECONCILE_DAILY_JSON,
                output_json=WORK_TRACKING_STABILITY_WINDOW_LATEST_OPS_CYCLE_JSON,
                archive_dir=WORK_TRACKING_STABILITY_WINDOW_ARCHIVE_DIR,
                report_index_file=WORK_TRACKING_STABILITY_WINDOW_INDEX_NDJSON,
            )
        )
        steps.append(
            {
                'name': 'stability_window',
                'exit_code': int(stability_exit),
                'ok': int(stability_exit) == 0,
            }
        )
        if int(stability_exit) != 0 and not bool(args.continue_on_failure):
            return _finalize(
                root=root,
                run_id=run_id,
                args=args,
                steps=steps,
                output_path=output_path,
                archive_path=archive_path,
            )

    if bool(args.run_master_switch_snapshot):
        snapshot_primary = str(args.snapshot_primary_provider or source_provider)
        snapshot_secondary = str(args.snapshot_secondary_provider or target_provider)
        snapshot_exit = master_switch_snapshot._run(  # noqa: SLF001
            SimpleNamespace(
                primary_provider=snapshot_primary,
                secondary_provider=snapshot_secondary,
                require_ready=bool(args.snapshot_require_ready),
                allow_drift=bool(args.snapshot_allow_drift),
                continue_on_failure=bool(args.snapshot_continue_on_failure),
                mirror_apply=False,
                mirror_prune_stale=False,
                run_cutover_dry_run=bool(args.snapshot_run_cutover_dry_run),
                cutover_profile=mcp_profile_for_provider(snapshot_primary),
                cutover_stage='plan',
                cutover_check_live=False,
                cutover_timeout_seconds=8,
                cutover_strict_readiness=True,
                env_file=env_file,
                no_env_file=no_env_file,
                use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
                run_id=run_id,
                artifact_root=WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR + '/ops_cycle',
                archive_dir=WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR + '/ops_cycle',
                latest_output_json=WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_OPS_CYCLE_JSON,
                index_file=WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_OPS_CYCLE_NDJSON,
            )
        )
        steps.append(
            {
                'name': 'master_switch_snapshot',
                'exit_code': int(snapshot_exit),
                'ok': int(snapshot_exit) == 0,
                'primary_provider': snapshot_primary,
                'secondary_provider': snapshot_secondary,
            }
        )
        if int(snapshot_exit) != 0 and not bool(args.continue_on_failure):
            return _finalize(
                root=root,
                run_id=run_id,
                args=args,
                steps=steps,
                output_path=output_path,
                archive_path=archive_path,
            )

    return _finalize(
        root=root,
        run_id=run_id,
        args=args,
        steps=steps,
        output_path=output_path,
        archive_path=archive_path,
    )


def _finalize(  # noqa: PLR0913
    *,
    root: Path,
    run_id: str,
    args: SimpleNamespace,
    steps: List[Dict[str, object]],
    output_path: Path,
    archive_path: Path,
) -> int:
    """Write cycle report, index, and return aggregate exit code."""
    failed_steps = [step for step in steps if not bool(step.get('ok'))]
    status = 'pass' if not failed_steps else 'blocked'
    payload = {
        'generated_at': _utc_now(),
        'run_id': run_id,
        'source_provider': str(args.source_provider),
        'target_provider': str(args.target_provider),
        'inputs': {
            'run_daily_reconcile': bool(args.run_daily_reconcile),
            'run_stability_window': bool(args.run_stability_window),
            'run_master_switch_snapshot': bool(args.run_master_switch_snapshot),
            'daily_exit_on_drift': bool(args.daily_exit_on_drift),
            'stability_required_runs': int(args.stability_required_runs),
            'stability_max_allowed_drift': int(args.stability_max_allowed_drift),
            'stability_require_ok_status': bool(args.stability_require_ok_status),
            'snapshot_require_ready': bool(args.snapshot_require_ready),
            'snapshot_allow_drift': bool(args.snapshot_allow_drift),
            'snapshot_continue_on_failure': bool(args.snapshot_continue_on_failure),
            'snapshot_run_cutover_dry_run': bool(args.snapshot_run_cutover_dry_run),
            'continue_on_failure': bool(args.continue_on_failure),
            'env_file': str(args.env_file),
            'no_env_file': bool(args.no_env_file),
            'use_mcp_auth_token_fallback': bool(args.use_mcp_auth_token_fallback),
        },
        'steps': steps,
        'summary': {
            'status': status,
            'step_count': len(steps),
            'failed_count': len(failed_steps),
            'failed_steps': [str(item.get('name') or '') for item in failed_steps],
        },
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_text = json.dumps(payload, indent=2, ensure_ascii=True) + '\n'
    output_path.write_text(report_text, encoding='utf-8', newline='\n')
    archive_path.write_text(report_text, encoding='utf-8', newline='\n')

    index_entry = {
        'generated_at': _utc_now(),
        'run_id': run_id,
        'status': status,
        'step_count': len(steps),
        'failed_count': len(failed_steps),
        'exit_code': 0 if not failed_steps else 1,
        'archive_path': _to_repo_relative(root=root, path=archive_path),
        'latest_path': _to_repo_relative(root=root, path=output_path),
    }
    index_path = root / str(args.index_file)
    index_path.parent.mkdir(parents=True, exist_ok=True)
    with index_path.open('a', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(index_entry, ensure_ascii=True) + '\n')

    emit_line(
        'Work-tracking ops cycle: status={0} failed={1} output={2}'.format(
            status,
            len(failed_steps),
            output_path,
        )
    )
    return 0 if not failed_steps else 1


def _to_repo_relative(*, root: Path, path: Path) -> str:
    """Return path relative to repo root when possible."""
    try:
        return str(path.relative_to(root)).replace('\\', '/')
    except ValueError:
        return str(path)


def _safe_id(value: str) -> str:
    """Normalize run-id into safe token."""
    if not value:
        return 'ops-cycle'
    chars = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            chars.append(ch)
        else:
            chars.append('_')
    token = ''.join(chars).strip('_')
    return token or 'ops-cycle'


def _utc_now() -> str:
    """Return current UTC timestamp string."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _utc_stamp() -> str:
    """Return current UTC timestamp token."""
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
