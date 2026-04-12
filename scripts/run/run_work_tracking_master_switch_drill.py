#!/usr/bin/env python
"""Run forward + rollback work-tracking master-switch drill in one bundle."""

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
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_DIR
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_JSON
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.repo.work_tracking_policy import mcp_profile_for_provider
from di_effect_tooling.work_tracking.provider import resolve_work_provider_name
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from di_effect_tooling.work_tracking.runtime_env import load_work_tracking_env_overlay
from di_effect_tooling.work_tracking.runtime_env import temporary_env_overlay
from scripts.run import run_work_tracking_cutover_dry_run as cutover_dry_run
from scripts.run import run_work_tracking_dual_track_reconcile as reconcile
from scripts.run import run_work_tracking_provider as provider_check
from scripts.run import run_work_tracking_state_mirror as state_mirror

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_PRIMARY_PROVIDER = default_master_provider()
DEFAULT_SECONDARY_PROVIDER = ''
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_OUTPUT_JSON = WORK_TRACKING_MASTER_SWITCH_DRILL_JSON
DEFAULT_ARTIFACT_DIR = WORK_TRACKING_MASTER_SWITCH_DRILL_DIR
DEFAULT_CUTOVER_PROFILE = ''
DEFAULT_CUTOVER_STAGE = 'plan'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run one forward + rollback work-tracking provider switch drill.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    primary_provider: str = typer.Option(
        DEFAULT_PRIMARY_PROVIDER,
        '--primary-provider',
        help='Primary provider for forward lane (usually single-master).',
    ),
    secondary_provider: str = typer.Option(
        DEFAULT_SECONDARY_PROVIDER,
        '--secondary-provider',
        help='Secondary provider for rollback lane (default: first adapter provider).',
    ),
    require_ready: bool = typer.Option(
        True,
        '--require-ready/--allow-unready',
        help='Fail provider status step when credentials are missing.',
    ),
    allow_drift: bool = typer.Option(
        False,
        '--allow-drift/--exit-on-drift',
        help='Allow reconcile drift in migration drill windows.',
    ),
    continue_on_failure: bool = typer.Option(
        True,
        '--continue-on-failure/--fail-fast',
        help='Continue running remaining steps after failures.',
    ),
    mirror_apply: bool = typer.Option(
        False,
        '--mirror-apply/--mirror-dry-run',
        help='Apply state mirror actions instead of dry-run planning.',
    ),
    mirror_prune_stale: bool = typer.Option(
        False,
        '--mirror-prune-stale/--mirror-keep-stale',
        help='Allow mirror step to close target-only stale tasks.',
    ),
    run_cutover_dry_run: bool = typer.Option(
        False,
        '--run-cutover-dry-run/--skip-cutover-dry-run',
        help='Run one pre/post cutover bundle in the same drill report.',
    ),
    cutover_profile: str = typer.Option(
        DEFAULT_CUTOVER_PROFILE,
        '--cutover-profile',
        help='MCP profile passed to cutover dry-run steps (default: primary-provider mapping).',
    ),
    cutover_stage: str = typer.Option(
        DEFAULT_CUTOVER_STAGE,
        '--cutover-stage',
        help='MCP stage passed to cutover dry-run steps.',
    ),
    cutover_check_live: bool = typer.Option(
        False,
        '--cutover-check-live/--cutover-no-check-live',
        help='Enable live HTTP checks in cutover dry-run steps.',
    ),
    cutover_timeout_seconds: int = typer.Option(
        8,
        '--cutover-timeout-seconds',
        min=1,
        help='HTTP timeout passed to cutover dry-run steps.',
    ),
    cutover_strict_readiness: bool = typer.Option(
        True,
        '--cutover-strict-readiness/--cutover-no-strict-readiness',
        help='Use strict readiness in cutover dry-run steps.',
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
        help=WORK_TRACKING_MCP_FALLBACK_OPTION_HELP,
    ),
    output_json: str = typer.Option(
        DEFAULT_OUTPUT_JSON,
        '--output-json',
        help='Aggregate drill report output path.',
    ),
    artifact_dir: str = typer.Option(
        DEFAULT_ARTIFACT_DIR,
        '--artifact-dir',
        help='Artifact directory used by sub-steps.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run forward+rollback master switch drill and emit one JSON report."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        primary_provider=primary_provider,
        secondary_provider=secondary_provider,
        require_ready=require_ready,
        allow_drift=allow_drift,
        continue_on_failure=continue_on_failure,
        mirror_apply=mirror_apply,
        mirror_prune_stale=mirror_prune_stale,
        run_cutover_dry_run=run_cutover_dry_run,
        cutover_profile=cutover_profile,
        cutover_stage=cutover_stage,
        cutover_check_live=cutover_check_live,
        cutover_timeout_seconds=cutover_timeout_seconds,
        cutover_strict_readiness=cutover_strict_readiness,
        env_file=env_file,
        no_env_file=no_env_file,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
        output_json=output_json,
        artifact_dir=artifact_dir,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run drill lanes and persist one aggregate report."""
    root = repo_root()
    primary_provider = resolve_work_provider_name(str(args.primary_provider))
    secondary_raw = str(args.secondary_provider or '').strip()
    secondary_provider = resolve_work_provider_name(
        secondary_raw or _default_secondary_provider(primary_provider)
    )
    if primary_provider == secondary_provider:
        raise typer.BadParameter('primary-provider and secondary-provider must be different')
    resolved_cutover_profile = str(
        args.cutover_profile or mcp_profile_for_provider(primary_provider)
    )

    overlay, overlay_meta = load_work_tracking_env_overlay(
        root=root,
        env_file=str(args.env_file),
        no_env_file=bool(args.no_env_file),
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
    )

    steps: List[Dict[str, object]] = []
    with temporary_env_overlay(overlay):
        if bool(args.run_cutover_dry_run):
            _run_cutover_step(
                root=root,
                args=args,
                cutover_profile=resolved_cutover_profile,
                primary_provider=primary_provider,
                secondary_provider=secondary_provider,
                phase='pre',
                steps=steps,
            )
            if _should_stop(steps=steps, continue_on_failure=bool(args.continue_on_failure)):
                return _finalize_and_exit(
                    root=root,
                    args=args,
                    primary_provider=primary_provider,
                    secondary_provider=secondary_provider,
                    steps=steps,
                    overlay=overlay,
                    overlay_meta=overlay_meta,
                )

        lanes = [
            {
                'lane': 'forward',
                'source_provider': primary_provider,
                'target_provider': secondary_provider,
            },
            {
                'lane': 'rollback',
                'source_provider': secondary_provider,
                'target_provider': primary_provider,
            },
        ]
        for lane in lanes:
            lane_name = str(lane['lane'])
            source_provider = str(lane['source_provider'])
            target_provider = str(lane['target_provider'])

            _run_provider_step(
                root=root,
                args=args,
                primary_provider=primary_provider,
                lane=lane_name,
                provider_name=source_provider,
                steps=steps,
            )
            if _should_stop(steps=steps, continue_on_failure=bool(args.continue_on_failure)):
                break

            _run_reconcile_step(
                root=root,
                args=args,
                lane=lane_name,
                source_provider=source_provider,
                target_provider=target_provider,
                steps=steps,
            )
            if _should_stop(steps=steps, continue_on_failure=bool(args.continue_on_failure)):
                break

            _run_state_mirror_step(
                root=root,
                args=args,
                lane=lane_name,
                source_provider=source_provider,
                target_provider=target_provider,
                steps=steps,
            )
            if _should_stop(steps=steps, continue_on_failure=bool(args.continue_on_failure)):
                break

        if bool(args.run_cutover_dry_run) and not _should_stop(
            steps=steps,
            continue_on_failure=bool(args.continue_on_failure),
        ):
            _run_cutover_step(
                root=root,
                args=args,
                cutover_profile=resolved_cutover_profile,
                primary_provider=primary_provider,
                secondary_provider=secondary_provider,
                phase='post',
                steps=steps,
            )

    return _finalize_and_exit(
        root=root,
        args=args,
        primary_provider=primary_provider,
        secondary_provider=secondary_provider,
        steps=steps,
        overlay=overlay,
        overlay_meta=overlay_meta,
    )


def _run_provider_step(
    *,
    root: Path,
    args: SimpleNamespace,
    primary_provider: str,
    lane: str,
    provider_name: str,
    steps: List[Dict[str, object]],
) -> None:
    """Execute one provider status check step."""
    is_primary = provider_name == primary_provider
    output_json = _artifact_rel_path(args=args, filename='provider.{0}.json'.format(lane))
    provider_args = SimpleNamespace(
        provider=provider_name,
        require_ready=bool(args.require_ready),
        enforce_single_master=bool(is_primary),
        allow_adapter_mode=not bool(is_primary),
        mcp_profile=None,
        json_output=False,
    )
    exit_code = provider_check._run(provider_args)  # noqa: SLF001
    payload = provider_check.resolve_control_plane_lock_status(
        provider_name,
        allow_adapter_mode=not bool(is_primary),
        enforce_single_master=bool(is_primary),
    )
    payload['require_ready'] = bool(args.require_ready)
    payload['lane'] = lane
    payload['provider'] = provider_name
    payload['exit_code'] = int(exit_code)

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
            'lane': lane,
            'name': 'provider_status',
            'source_provider': provider_name,
            'target_provider': '',
            'exit_code': int(exit_code),
            'ok': bool(exit_code == 0),
            'status': 'pass' if exit_code == 0 else 'blocked',
            'output_json': output_json,
            'drift_count': 0,
            'failed_actions': 0,
        }
    )


def _run_reconcile_step(
    *,
    root: Path,
    args: SimpleNamespace,
    lane: str,
    source_provider: str,
    target_provider: str,
    steps: List[Dict[str, object]],
) -> None:
    """Execute one dual-track reconcile step."""
    output_json = _artifact_rel_path(
        args=args,
        filename='dual_track_reconcile.{0}.json'.format(lane),
    )
    reconcile_args = SimpleNamespace(
        source_provider=source_provider,
        target_provider=target_provider,
        max_diffs=200,
        exit_on_drift=not bool(args.allow_drift),
        output_json=output_json,
        env_file=str(args.env_file),
        no_env_file=bool(args.no_env_file),
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
    )
    exit_code = reconcile._run(reconcile_args)  # noqa: SLF001
    payload = _read_json(root / output_json)
    summary = payload.get('summary')
    if not isinstance(summary, dict):
        summary = {}
    drift_count = _safe_int(summary.get('drift_count'), default=0)
    errors = summary.get('errors')
    errors_list = errors if isinstance(errors, list) else []
    drift_only_failure = int(exit_code) != 0 and not errors_list and int(drift_count) > 0
    pass_with_drift = bool(args.allow_drift) and int(drift_count) > 0
    ok = bool(exit_code == 0) or bool(args.allow_drift and drift_only_failure)
    if bool(ok) and pass_with_drift:
        status = 'pass_with_drift'
    else:
        status = 'pass' if bool(ok) else 'blocked'

    steps.append(
        {
            'lane': lane,
            'name': 'dual_track_reconcile',
            'source_provider': source_provider,
            'target_provider': target_provider,
            'exit_code': int(exit_code),
            'ok': bool(ok),
            'status': status,
            'output_json': output_json,
            'drift_count': int(drift_count),
            'drift_allowed': bool(args.allow_drift),
            'drift_only_failure': bool(drift_only_failure),
            'reconcile_errors': list(errors_list),
            'failed_actions': 0,
        }
    )


def _run_state_mirror_step(
    *,
    root: Path,
    args: SimpleNamespace,
    lane: str,
    source_provider: str,
    target_provider: str,
    steps: List[Dict[str, object]],
) -> None:
    """Execute one state-mirror drill step."""
    output_json = _artifact_rel_path(args=args, filename='state_mirror.{0}.json'.format(lane))
    mirror_args = SimpleNamespace(
        source_provider=source_provider,
        target_provider=target_provider,
        apply=bool(args.mirror_apply),
        prune_stale=bool(args.mirror_prune_stale),
        env_file=str(args.env_file),
        no_env_file=bool(args.no_env_file),
        report_json=output_json,
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
        owner='work-tracking-master-switch-drill',
    )
    exit_code = state_mirror._run(mirror_args)  # noqa: SLF001
    payload = _read_json(root / output_json)
    metrics = payload.get('metrics')
    if not isinstance(metrics, dict):
        metrics = {}
    failed_actions = _safe_int(metrics.get('failed_actions'), default=0)

    steps.append(
        {
            'lane': lane,
            'name': 'state_mirror',
            'source_provider': source_provider,
            'target_provider': target_provider,
            'exit_code': int(exit_code),
            'ok': bool(exit_code == 0),
            'status': 'pass' if exit_code == 0 else 'blocked',
            'output_json': output_json,
            'drift_count': 0,
            'failed_actions': int(failed_actions),
            'apply_mode': bool(args.mirror_apply),
        }
    )


def _run_cutover_step(
    *,
    root: Path,
    args: SimpleNamespace,
    cutover_profile: str,
    primary_provider: str,
    secondary_provider: str,
    phase: str,
    steps: List[Dict[str, object]],
) -> None:
    """Execute one cutover dry-run bundle step."""
    output_json = _artifact_rel_path(
        args=args,
        filename='cutover_dry_run.{0}.json'.format(phase),
    )
    cutover_args = SimpleNamespace(
        profile=str(cutover_profile),
        stage=str(args.cutover_stage),
        source_provider=primary_provider,
        target_provider=secondary_provider,
        env_file=str(args.env_file),
        no_env_file=bool(args.no_env_file),
        check_live=bool(args.cutover_check_live),
        timeout_seconds=int(args.cutover_timeout_seconds),
        strict_readiness=bool(args.cutover_strict_readiness),
        allow_reconcile_drift=bool(args.allow_drift),
        continue_on_failure=True,
        output_json=output_json,
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
    )
    exit_code = cutover_dry_run._run(cutover_args)  # noqa: SLF001
    payload = _read_json(root / output_json)
    summary = payload.get('summary')
    if not isinstance(summary, dict):
        summary = {}

    steps.append(
        {
            'lane': 'preflight' if phase == 'pre' else 'postflight',
            'name': 'cutover_dry_run',
            'source_provider': primary_provider,
            'target_provider': secondary_provider,
            'exit_code': int(exit_code),
            'ok': bool(exit_code == 0),
            'status': 'pass' if exit_code == 0 else 'blocked',
            'output_json': output_json,
            'drift_count': 0,
            'failed_actions': _safe_int(summary.get('failed_count'), default=0),
            'phase': phase,
        }
    )


def _should_stop(*, steps: List[Dict[str, object]], continue_on_failure: bool) -> bool:
    """Return whether drill should stop after latest step result."""
    if continue_on_failure:
        return False
    if not steps:
        return False
    return not bool(steps[-1].get('ok'))


def _finalize_and_exit(
    *,
    root: Path,
    args: SimpleNamespace,
    primary_provider: str,
    secondary_provider: str,
    steps: List[Dict[str, object]],
    overlay: Dict[str, str],
    overlay_meta: Dict[str, bool],
) -> int:
    """Write aggregate report and return exit status."""
    failed = [step for step in steps if not bool(step.get('ok'))]
    payload = {
        'generated_at': _utc_now(),
        'primary_provider': primary_provider,
        'secondary_provider': secondary_provider,
        'inputs': {
            'require_ready': bool(args.require_ready),
            'allow_drift': bool(args.allow_drift),
            'continue_on_failure': bool(args.continue_on_failure),
            'mirror_apply': bool(args.mirror_apply),
            'mirror_prune_stale': bool(args.mirror_prune_stale),
            'run_cutover_dry_run': bool(args.run_cutover_dry_run),
            'env_file': str(args.env_file),
            'no_env_file': bool(args.no_env_file),
            'use_mcp_auth_token_fallback': bool(args.use_mcp_auth_token_fallback),
            'artifact_dir': str(args.artifact_dir),
        },
        'env_overlay': {
            'applied_keys': sorted(overlay.keys()),
            'applied_count': len(overlay),
            'token_fallback_applied': bool(overlay_meta.get('token_fallback_applied')),
            'url_fallback_applied': bool(overlay_meta.get('url_fallback_applied')),
        },
        'steps': steps,
        'summary': {
            'status': _summary_status(failed=failed, steps=steps),
            'step_count': len(steps),
            'failed_count': len(failed),
            'failed_steps': [
                '{0}:{1}'.format(str(step.get('lane') or ''), str(step.get('name') or ''))
                for step in failed
            ],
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
        'Master switch drill: status={0} failed={1} output={2}'.format(
            payload['summary']['status'],
            payload['summary']['failed_count'],
            output_path,
        )
    )
    return 0 if not failed else 1


def _summary_status(*, failed: List[Dict[str, object]], steps: List[Dict[str, object]]) -> str:
    """Resolve aggregate status from steps."""
    if failed:
        return 'blocked'
    if any(str(step.get('status') or '') == 'pass_with_drift' for step in steps):
        return 'pass_with_drift'
    return 'pass'


def _default_secondary_provider(primary_provider: str) -> str:
    """Resolve default secondary provider from adapter-only policy list."""
    return default_adapter_provider(primary_provider)


def _artifact_rel_path(*, args: SimpleNamespace, filename: str) -> str:
    """Build artifact path under drill artifact directory."""
    root = str(args.artifact_dir or '').replace('\\', '/').strip('/')
    if not root:
        return filename
    return '{0}/{1}'.format(root, filename)


def _read_json(path: Path) -> Dict[str, object]:
    """Read JSON object from one file path with fallback."""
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


def _utc_now() -> str:
    """Return current UTC timestamp string."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
