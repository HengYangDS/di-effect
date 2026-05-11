"""Work-tracking provider reconcile command.

Responsibility: compare canonical task state between two work-tracking providers.
Usage: invoke via `di-effect repo workflow reconcile`.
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
_DEFAULT_MAX_DIFFS = 200
_DEFAULT_OUTPUT_JSON = '/'.join((WORK_TRACKING_ARTIFACTS_ROOT, 'reconcile', 'latest.json'))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Reconcile canonical work-tracking state between providers.',
    add_completion=False,
)


@app.command(help='Reconcile canonical work-tracking state between providers.')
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
        help='Target provider compared against source state.',
    ),
    max_diffs: int = typer.Option(
        _DEFAULT_MAX_DIFFS,
        '--max-diffs',
        help='Maximum drift records to include in the report.',
    ),
    exit_on_drift: bool = typer.Option(
        True,
        '--exit-on-drift/--allow-drift',
        help='Return a non-zero exit code when drift is present.',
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
        help='Latest reconcile report path.',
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
    """Run one provider reconcile."""
    return run_local_prepared_command(locals(), runner=run_reconcile)


# ============================================================================
# Public API
# ============================================================================


def run_reconcile(args: RuntimeNamespace) -> int:
    """Execute one provider reconcile and publish its report."""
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
        diffs = sync_runtime.compare_task_states(
            source_tasks=source_tasks,
            target_tasks=target_tasks,
            max_diffs=max(0, int(getattr(args, 'max_diffs', _DEFAULT_MAX_DIFFS) or 0)),
        )
    report = sync_reports.build_reconcile_report(
        source_provider=source_provider,
        target_provider=target_provider,
        source_tasks=source_tasks,
        target_tasks=target_tasks,
        source_metadata=source_metadata,
        target_metadata=target_metadata,
        diffs=diffs,
    )
    report_path = _write_reconcile_report(root, args, report)
    summary = sync_reports.report_summary(report)
    emit_line(
        'Reconcile: status={} drift={} report={}'.format(
            summary.get('status'),
            summary.get('drift_count'),
            report_path,
        )
    )
    return sync_reports.reconcile_exit_code(
        report,
        exit_on_drift=bool(getattr(args, 'exit_on_drift', True)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _provider_arg(args: RuntimeNamespace, field: str, fallback: str) -> str:
    return str(getattr(args, field, '') or fallback).strip().lower()


def _write_reconcile_report(
    root: Path,
    args: RuntimeNamespace,
    payload: dict,
) -> Path:
    output_json = str(getattr(args, 'output_json', '') or _DEFAULT_OUTPUT_JSON).strip()
    output_path = _repo_path(root, output_json)
    latest_path, _history_path = write_json_mapping_report(
        payload,
        output_json_path=output_path,
        history_stem='reconcile',
    )
    return latest_path


def _repo_path(root: Path, value: str) -> Path:
    candidate = Path(str(value or '').strip())
    return candidate if candidate.is_absolute() else root / candidate


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
