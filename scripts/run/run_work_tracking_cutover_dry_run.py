#!/usr/bin/env python
"""Run a bundled work-tracking cutover dry-run across key validation steps."""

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
from di_effect_tooling.repo.root import repo_root
from scripts.checks import check_work_tracking_control_plane_lock as lock_check
from scripts.run import run_work_tracking_dual_track_reconcile as reconcile
from scripts.run import run_youtrack_channel_poc as youtrack_poc

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_PROFILE = 'agentic-team'
DEFAULT_STAGE = 'plan'
DEFAULT_SOURCE_PROVIDER = 'gitlab'
DEFAULT_TARGET_PROVIDER = 'youtrack'
DEFAULT_ENV_FILE = '.config/env/tools/.env.tools.local'
DEFAULT_OUTPUT = 'var/artifacts/work_tracking/cutover_dry_run.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run work-tracking cutover dry-run bundle.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    profile: str = typer.Option(
        DEFAULT_PROFILE,
        '--profile',
        help='MCP profile used by YouTrack PoC step.',
    ),
    stage: str = typer.Option(
        DEFAULT_STAGE,
        '--stage',
        help='MCP stage used by YouTrack PoC step.',
    ),
    source_provider: str = typer.Option(
        DEFAULT_SOURCE_PROVIDER,
        '--source-provider',
        help='Source provider for dual-track reconcile.',
    ),
    target_provider: str = typer.Option(
        DEFAULT_TARGET_PROVIDER,
        '--target-provider',
        help='Target provider for dual-track reconcile.',
    ),
    env_file: str = typer.Option(
        DEFAULT_ENV_FILE,
        '--env-file',
        help='Dotenv file path for environment overlay.',
    ),
    no_env_file: bool = typer.Option(
        False,
        '--no-env-file',
        help='Skip dotenv overlay and use process env only.',
    ),
    check_live: bool = typer.Option(
        True,
        '--check-live/--no-check-live',
        help='Enable live probes in YouTrack PoC step.',
    ),
    timeout_seconds: int = typer.Option(
        8,
        '--timeout-seconds',
        help='HTTP timeout for PoC live probes.',
    ),
    strict_readiness: bool = typer.Option(
        True,
        '--strict-readiness/--no-strict-readiness',
        help='Enable strict readiness for control-plane lock check.',
    ),
    allow_reconcile_drift: bool = typer.Option(
        False,
        '--allow-reconcile-drift/--exit-on-reconcile-drift',
        help='Allow dual-track drift as non-blocking when reconcile has no adapter errors.',
    ),
    continue_on_failure: bool = typer.Option(
        True,
        '--continue-on-failure/--fail-fast',
        help='Continue running remaining steps when one step fails.',
    ),
    output_json: str = typer.Option(
        DEFAULT_OUTPUT,
        '--output-json',
        help='Bundle report output path.',
    ),
    use_mcp_auth_token_fallback: bool = typer.Option(
        True,
        '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
        help='Fill missing DI_EFFECT_YOUTRACK_TOKEN from YOUTRACK_MCP_AUTH_HEADER.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Execute cutover dry-run bundle and emit one report."""
    args = SimpleNamespace(
        profile=profile,
        stage=stage,
        source_provider=source_provider,
        target_provider=target_provider,
        env_file=env_file,
        no_env_file=no_env_file,
        check_live=check_live,
        timeout_seconds=timeout_seconds,
        strict_readiness=strict_readiness,
        allow_reconcile_drift=allow_reconcile_drift,
        continue_on_failure=continue_on_failure,
        output_json=output_json,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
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
    """Run bundled dry-run steps and write aggregate report."""
    root = repo_root()
    steps: List[Dict[str, object]] = []

    lock_output = 'var/artifacts/work_tracking/control_plane_lock_check.cutover.json'
    lock_exit = lock_check._run(  # noqa: SLF001
        strict_readiness=bool(args.strict_readiness),
        env_file=str(args.env_file),
        no_env_file=bool(args.no_env_file),
        output_json=lock_output,
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
    )
    steps.append(
        {
            'name': 'control_plane_lock',
            'exit_code': int(lock_exit),
            'ok': lock_exit == 0,
            'output_json': lock_output,
        }
    )
    if lock_exit != 0 and not bool(args.continue_on_failure):
        return _finalize_and_exit(root=root, args=args, steps=steps)

    poc_output = 'var/artifacts/work_tracking/youtrack_channel_poc.cutover.json'
    poc_exit = youtrack_poc._run(  # noqa: SLF001
        SimpleNamespace(
            profile=str(args.profile),
            stage=str(args.stage),
            provider=str(args.target_provider),
            env_file=str(args.env_file),
            no_env_file=bool(args.no_env_file),
            check_live=bool(args.check_live),
            timeout_seconds=int(args.timeout_seconds),
            output_json=poc_output,
            use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
        )
    )
    steps.append(
        {
            'name': 'youtrack_channel_poc',
            'exit_code': int(poc_exit),
            'ok': poc_exit == 0,
            'output_json': poc_output,
        }
    )
    if poc_exit != 0 and not bool(args.continue_on_failure):
        return _finalize_and_exit(root=root, args=args, steps=steps)

    reconcile_output = 'var/artifacts/work_tracking/dual_track_reconcile.cutover.json'
    reconcile_exit = reconcile._run(  # noqa: SLF001
        SimpleNamespace(
            source_provider=str(args.source_provider),
            target_provider=str(args.target_provider),
            max_diffs=200,
            exit_on_drift=True,
            output_json=reconcile_output,
            env_file=str(args.env_file),
            no_env_file=bool(args.no_env_file),
            use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
        )
    )
    reconcile_payload = _read_json(root / reconcile_output)
    reconcile_summary = reconcile_payload.get('summary')
    if not isinstance(reconcile_summary, dict):
        reconcile_summary = {}
    drift_count = _safe_int(reconcile_summary.get('drift_count'), default=0)
    errors = reconcile_summary.get('errors')
    errors_list = errors if isinstance(errors, list) else []
    drift_only_failure = (
        int(reconcile_exit) != 0 and not errors_list and int(drift_count) > 0
    )
    reconcile_ok = bool(reconcile_exit == 0) or (
        bool(args.allow_reconcile_drift) and drift_only_failure
    )
    steps.append(
        {
            'name': 'dual_track_reconcile',
            'exit_code': int(reconcile_exit),
            'ok': bool(reconcile_ok),
            'output_json': reconcile_output,
            'drift_count': int(drift_count),
            'drift_allowed': bool(args.allow_reconcile_drift),
            'drift_only_failure': bool(drift_only_failure),
            'errors': list(errors_list),
            'status': 'pass_with_drift'
            if bool(reconcile_ok) and bool(drift_only_failure)
            else ('pass' if bool(reconcile_ok) else 'blocked'),
        }
    )

    return _finalize_and_exit(root=root, args=args, steps=steps)


def _finalize_and_exit(*, root: Path, args: SimpleNamespace, steps: List[Dict[str, object]]) -> int:
    """Persist dry-run bundle report and return aggregate exit code."""
    failed = [step for step in steps if not bool(step.get('ok'))]
    payload = {
        'generated_at': _utc_now(),
        'profile': str(args.profile),
        'stage': str(args.stage),
        'source_provider': str(args.source_provider),
        'target_provider': str(args.target_provider),
        'strict_readiness': bool(args.strict_readiness),
        'allow_reconcile_drift': bool(args.allow_reconcile_drift),
        'check_live': bool(args.check_live),
        'continue_on_failure': bool(args.continue_on_failure),
        'use_mcp_auth_token_fallback': bool(args.use_mcp_auth_token_fallback),
        'steps': steps,
        'summary': {
            'status': _summary_status(failed=failed, steps=steps),
            'step_count': len(steps),
            'failed_count': len(failed),
            'failed_steps': [str(step.get('name') or '') for step in failed],
        },
    }
    output_path = root / str(args.output_json)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
    emit_line(
        'Cutover dry-run: status={0} failed={1} output={2}'.format(
            payload['summary']['status'],
            payload['summary']['failed_count'],
            output_path,
        )
    )
    return 0 if not failed else 1


def _utc_now() -> str:
    """Return current UTC timestamp string."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _summary_status(*, failed: List[Dict[str, object]], steps: List[Dict[str, object]]) -> str:
    """Return aggregate summary status."""
    if failed:
        return 'blocked'
    if any(str(step.get('status') or '') == 'pass_with_drift' for step in steps):
        return 'pass_with_drift'
    return 'pass'


def _read_json(path: Path) -> Dict[str, object]:
    """Read one JSON object from disk with fallback."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}


def _safe_int(raw: object, *, default: int) -> int:
    """Parse integer value with fallback."""
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
