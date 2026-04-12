#!/usr/bin/env python
"""Run a bundled work-tracking cutover dry-run across key validation steps."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_CUTOVER_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_CUTOVER_DRY_RUN_JSON
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_DUAL_TRACK_RECONCILE_CUTOVER_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_STATE_MIRROR_CUTOVER_JSON
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_YOUTRACK_CHANNEL_POC_CUTOVER_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.repo.work_tracking_defaults import (
    work_tracking_provider_acceptance_cutover_json,
)
from di_effect_tooling.repo.work_tracking_policy import mcp_profile_for_provider
from di_effect_tooling.work_tracking.provider import resolve_work_provider_name
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from di_effect_tooling.work_tracking.runtime_env import load_work_tracking_env_overlay
from di_effect_tooling.work_tracking.runtime_env import temporary_env_overlay
from scripts.checks import check_work_tracking_control_plane_lock as lock_check
from scripts.run import run_work_tracking_dual_track_reconcile as reconcile
from scripts.run import run_work_tracking_provider as provider_check
from scripts.run import run_work_tracking_state_mirror as state_mirror
from scripts.run import run_youtrack_channel_poc as youtrack_poc

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_PROFILE = ''
DEFAULT_STAGE = 'plan'
DEFAULT_SOURCE_PROVIDER = default_master_provider()
DEFAULT_TARGET_PROVIDER = default_adapter_provider(
    DEFAULT_SOURCE_PROVIDER,
    exclude=('control_plane',),
)
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_OUTPUT = WORK_TRACKING_CUTOVER_DRY_RUN_JSON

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
        help='MCP profile used by acceptance/PoC steps (default: source-provider mapping).',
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
    mirror_apply: bool = typer.Option(
        False,
        '--mirror-apply/--mirror-dry-run',
        help='Apply state-mirror actions during cutover acceptance.',
    ),
    mirror_prune_stale: bool = typer.Option(
        False,
        '--mirror-prune-stale/--mirror-keep-stale',
        help='Allow mirror step to close target-only stale tasks.',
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
        help=WORK_TRACKING_MCP_FALLBACK_OPTION_HELP,
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Execute cutover dry-run bundle and emit one report."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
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
        mirror_apply=mirror_apply,
        mirror_prune_stale=mirror_prune_stale,
        continue_on_failure=continue_on_failure,
        output_json=output_json,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run bundled dry-run steps and write aggregate report."""
    root = repo_root()
    steps: List[Dict[str, object]] = []
    source_provider = resolve_work_provider_name(str(args.source_provider))
    target_provider = resolve_work_provider_name(str(args.target_provider))
    resolved_profile = str(args.profile or mcp_profile_for_provider(source_provider))
    if source_provider == target_provider:
        raise typer.BadParameter('source-provider and target-provider must be different')
    overlay, _ = load_work_tracking_env_overlay(
        root=root,
        env_file=str(args.env_file),
        no_env_file=bool(args.no_env_file),
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
    )
    with temporary_env_overlay(overlay):
        lock_output = WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_CUTOVER_JSON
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
            return _finalize_and_exit(
                root=root,
                args=args,
                steps=steps,
                profile=resolved_profile,
            )

        _run_provider_acceptance_step(
            root=root,
            args=args,
            role='source',
            provider=source_provider,
            allow_adapter_mode=False,
            enforce_mcp_profile=True,
            profile=resolved_profile,
            steps=steps,
        )
        if _should_stop(steps=steps, continue_on_failure=bool(args.continue_on_failure)):
            return _finalize_and_exit(
                root=root,
                args=args,
                steps=steps,
                profile=resolved_profile,
            )

        _run_provider_acceptance_step(
            root=root,
            args=args,
            role='target',
            provider=target_provider,
            allow_adapter_mode=True,
            enforce_mcp_profile=False,
            profile=resolved_profile,
            steps=steps,
        )
        if _should_stop(steps=steps, continue_on_failure=bool(args.continue_on_failure)):
            return _finalize_and_exit(
                root=root,
                args=args,
                steps=steps,
                profile=resolved_profile,
            )

        poc_output = WORK_TRACKING_YOUTRACK_CHANNEL_POC_CUTOVER_JSON
        poc_exit = youtrack_poc._run(  # noqa: SLF001
            SimpleNamespace(
                profile=resolved_profile,
                stage=str(args.stage),
                provider=source_provider,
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
            return _finalize_and_exit(
                root=root,
                args=args,
                steps=steps,
                profile=resolved_profile,
            )

        mirror_output = WORK_TRACKING_STATE_MIRROR_CUTOVER_JSON
        mirror_exit = state_mirror._run(  # noqa: SLF001
            SimpleNamespace(
                source_provider=source_provider,
                target_provider=target_provider,
                apply=bool(getattr(args, 'mirror_apply', False)),
                prune_stale=bool(getattr(args, 'mirror_prune_stale', False)),
                env_file=str(args.env_file),
                no_env_file=bool(args.no_env_file),
                report_json=mirror_output,
                use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
                owner='work-tracking-cutover-bundle',
            )
        )
        mirror_payload = _read_json(root / mirror_output)
        mirror_metrics = mirror_payload.get('metrics')
        if not isinstance(mirror_metrics, dict):
            mirror_metrics = {}
        mirror_action_counts = mirror_metrics.get('action_counts')
        if not isinstance(mirror_action_counts, dict):
            mirror_action_counts = {}
        steps.append(
            {
                'name': 'state_mirror',
                'exit_code': int(mirror_exit),
                'ok': mirror_exit == 0,
                'output_json': mirror_output,
                'planned_actions': _safe_int(mirror_metrics.get('planned_actions'), default=0),
                'failed_actions': _safe_int(mirror_metrics.get('failed_actions'), default=0),
                'state_error_count': _safe_int(mirror_metrics.get('state_error_count'), default=0),
                'action_counts': mirror_action_counts,
                'apply_mode': bool(getattr(args, 'mirror_apply', False)),
                'prune_stale': bool(getattr(args, 'mirror_prune_stale', False)),
                'status': 'pass' if int(mirror_exit) == 0 else 'blocked',
            }
        )
        if mirror_exit != 0 and not bool(args.continue_on_failure):
            return _finalize_and_exit(
                root=root,
                args=args,
                steps=steps,
                profile=resolved_profile,
            )

        reconcile_output = WORK_TRACKING_DUAL_TRACK_RECONCILE_CUTOVER_JSON
        reconcile_exit = reconcile._run(  # noqa: SLF001
            SimpleNamespace(
                source_provider=source_provider,
                target_provider=target_provider,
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
        drift_only_failure = int(reconcile_exit) != 0 and not errors_list and int(drift_count) > 0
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

    return _finalize_and_exit(root=root, args=args, steps=steps, profile=resolved_profile)


def _run_provider_acceptance_step(
    *,
    root: Path,
    args: SimpleNamespace,
    role: str,
    provider: str,
    allow_adapter_mode: bool,
    enforce_mcp_profile: bool,
    profile: str,
    steps: List[Dict[str, object]],
) -> None:
    """Run one provider acceptance gate and persist its report payload."""
    output_json = work_tracking_provider_acceptance_cutover_json(role)
    mcp_profile = str(profile) if enforce_mcp_profile else None
    provider_args = SimpleNamespace(
        provider=provider,
        require_ready=bool(args.strict_readiness),
        enforce_single_master=True,
        allow_adapter_mode=bool(allow_adapter_mode),
        mcp_profile=mcp_profile,
        json_output=False,
    )
    exit_code = provider_check._run(provider_args)  # noqa: SLF001
    payload = provider_check.resolve_control_plane_lock_status(
        provider,
        allow_adapter_mode=bool(allow_adapter_mode),
        enforce_single_master=True,
    )
    payload.update(
        {
            'role': role,
            'provider': provider,
            'mcp_profile': mcp_profile or '',
            'require_ready': bool(args.strict_readiness),
            'allow_adapter_mode': bool(allow_adapter_mode),
            'exit_code': int(exit_code),
        }
    )
    output_path = root / output_json
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document(
        output_path,
        payload,
        indent=2,
        ensure_ascii=True,
        encoding='utf-8',
    )
    steps.append(
        {
            'name': 'provider_acceptance_{0}'.format(role),
            'role': role,
            'provider': provider,
            'exit_code': int(exit_code),
            'ok': int(exit_code) == 0,
            'output_json': output_json,
            'status': 'pass' if int(exit_code) == 0 else 'blocked',
        }
    )


def _should_stop(*, steps: List[Dict[str, object]], continue_on_failure: bool) -> bool:
    """Return whether execution should stop after latest step result."""
    if continue_on_failure:
        return False
    if not steps:
        return False
    return not bool(steps[-1].get('ok'))


def _finalize_and_exit(
    *,
    root: Path,
    args: SimpleNamespace,
    steps: List[Dict[str, object]],
    profile: str,
) -> int:
    """Persist dry-run bundle report and return aggregate exit code."""
    failed = [step for step in steps if not bool(step.get('ok'))]
    payload = {
        'generated_at': _utc_now(),
        'profile': str(profile),
        'stage': str(args.stage),
        'source_provider': str(args.source_provider),
        'target_provider': str(args.target_provider),
        'strict_readiness': bool(args.strict_readiness),
        'allow_reconcile_drift': bool(args.allow_reconcile_drift),
        'mirror_apply': bool(getattr(args, 'mirror_apply', False)),
        'mirror_prune_stale': bool(getattr(args, 'mirror_prune_stale', False)),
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
    write_json_document(
        output_path,
        payload,
        indent=2,
        ensure_ascii=True,
        encoding='utf-8',
    )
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
    try:
        return load_optional_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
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
