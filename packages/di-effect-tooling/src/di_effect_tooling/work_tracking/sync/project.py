"""Work-tracking provider projection command.

Responsibility: project canonical task state from one provider into another provider.
Usage: invoke via `di-effect repo workflow projection`.
Boundary: CLI binding, env overlay, report publication, and sync-kernel dispatch only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

import di_effect_tooling.work_tracking.sync.reports as sync_reports
import di_effect_tooling.work_tracking.sync.runtime as sync_runtime
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.env_file import env_file_option
from di_effect_tooling.cli.runtime_support.contracts.env_file import no_env_file_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.publication import write_json_mapping_report
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_ARTIFACTS_ROOT
from di_effect_tooling.repo.work_tracking.providers import default_adapter_provider
from di_effect_tooling.repo.work_tracking.providers import default_master_provider
from di_effect_tooling.work_tracking.runtime.env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from di_effect_tooling.work_tracking.runtime.env import load_work_tracking_env_overlay
from di_effect_tooling.work_tracking.runtime.env import temporary_env_overlay

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_SOURCE_PROVIDER = default_master_provider()
_DEFAULT_TARGET_PROVIDER = default_adapter_provider(_DEFAULT_SOURCE_PROVIDER)
_DEFAULT_OUTPUT_JSON = '/'.join((WORK_TRACKING_ARTIFACTS_ROOT, 'projection', 'latest.json'))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Project canonical work-tracking state between providers.',
    add_completion=False,
)


@app.command(help='Project canonical work-tracking state between providers.')
def run(  # noqa: PLR0913
    ctx: typer.Context,
    source_provider: str = typer.Option(
        _DEFAULT_SOURCE_PROVIDER,
        '--source-provider',
        help='Source provider treated as the canonical task-state authority.',
    ),
    target_provider: str = typer.Option(
        _DEFAULT_TARGET_PROVIDER,
        '--target-provider',
        help='Target provider to update from source state.',
    ),
    apply: bool = typer.Option(
        False,
        '--apply/--dry-run',
        help='Apply planned mutations instead of only reporting the projection plan.',
    ),
    prune_stale: bool = typer.Option(
        False,
        '--prune-stale/--keep-stale',
        help='Close non-terminal target tasks that no longer exist in source state.',
    ),
    responsible_agent_id: str = typer.Option(
        '',
        '--responsible-agent-id',
        help='Agent id used for projected task mutations.',
    ),
    env_file: Optional[str] = env_file_option(
        help_text='Dotenv file path for provider environment overlay.'
    ),
    no_env_file: bool = no_env_file_option(
        help_text='Skip dotenv overlay and use process env only.'
    ),
    output_json: str = typer.Option(
        _DEFAULT_OUTPUT_JSON,
        '--output-json',
        '--report-json',
        help='Latest projection report path.',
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
    """Run one provider projection."""
    return run_local_prepared_command(locals(), runner=run_projection)


# ============================================================================
# Public API
# ============================================================================


def run_projection(args: RuntimeNamespace) -> int:
    """Execute one provider projection and publish its report."""
    root = repo_root()
    source_provider = _provider_arg(args, 'source_provider', _DEFAULT_SOURCE_PROVIDER)
    target_provider = _provider_arg(
        args,
        'target_provider',
        default_adapter_provider(source_provider),
    )
    overlay, _metadata = load_work_tracking_env_overlay(
        root=root,
        env_file=str(getattr(args, 'env_file', '') or '') or None,
        no_env_file=bool(getattr(args, 'no_env_file', False)),
        use_mcp_auth_token_fallback=bool(getattr(args, 'use_mcp_auth_token_fallback', True)),
    )
    with temporary_env_overlay(overlay):
        source_tasks, source_metadata = sync_runtime.load_task_state_snapshot(source_provider)
        target_tasks, target_metadata = sync_runtime.load_task_state_snapshot(target_provider)
        plan = sync_runtime.build_projection_plan(
            source_tasks=source_tasks,
            target_tasks=target_tasks,
            prune_stale=bool(getattr(args, 'prune_stale', False)),
        )
        apply_requested = bool(getattr(args, 'apply', False))
        apply_effective = apply_requested and not sync_runtime.state_error_records(
            {
                source_provider: source_metadata,
                target_provider: target_metadata,
            }
        )
        actions = (
            sync_runtime.apply_projection_actions(
                plan,
                target_provider=target_provider,
                responsible_agent_id=str(getattr(args, 'responsible_agent_id', '') or ''),
            )
            if apply_effective
            else sync_runtime.preview_projection_actions(plan)
        )
    report = sync_reports.build_projection_report(
        source_provider=source_provider,
        target_provider=target_provider,
        source_tasks=source_tasks,
        target_tasks=target_tasks,
        source_metadata=source_metadata,
        target_metadata=target_metadata,
        plan=plan,
        actions=actions,
        apply_requested=apply_requested,
        apply_effective=apply_effective,
        prune_stale=bool(getattr(args, 'prune_stale', False)),
    )
    report_path = _write_projection_report(root, args, report)
    summary = sync_reports.report_summary(report)
    emit_line(
        'Projection: status={} planned={} failed={} report={}'.format(
            summary.get('status'),
            summary.get('planned_actions'),
            summary.get('failed_actions'),
            report_path,
        )
    )
    return sync_reports.projection_exit_code(report)


# ============================================================================
# Private Helpers
# ============================================================================


def _provider_arg(args: RuntimeNamespace, field: str, fallback: str) -> str:
    return str(getattr(args, field, '') or fallback).strip().lower()


def _write_projection_report(
    root: Path,
    args: RuntimeNamespace,
    payload: dict,
) -> Path:
    output_json = str(getattr(args, 'output_json', '') or _DEFAULT_OUTPUT_JSON).strip()
    output_path = _repo_path(root, output_json)
    latest_path, _history_path = write_json_mapping_report(
        payload,
        output_json_path=output_path,
        history_stem='projection',
    )
    return latest_path


def _repo_path(root: Path, value: str) -> Path:
    candidate = Path(str(value or '').strip())
    return candidate if candidate.is_absolute() else root / candidate


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
