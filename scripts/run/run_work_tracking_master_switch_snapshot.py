#!/usr/bin/env python
"""Run and archive recurring work-tracking master-switch drill snapshots."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_stdlib.config.loaders.files import append_jsonl_mapping
from di_effect_stdlib.config.loaders.files import parse_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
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
    WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_JSONL,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.repo.work_tracking_policy import mcp_profile_for_provider
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from scripts.run import run_work_tracking_master_switch_drill as master_switch_drill

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_PRIMARY_PROVIDER = default_master_provider()
DEFAULT_SECONDARY_PROVIDER = ''
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_RUN_ID = ''
DEFAULT_ARCHIVE_DIR = WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR
DEFAULT_LATEST_OUTPUT_JSON = WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_JSON
DEFAULT_INDEX_FILE = WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_JSONL
DEFAULT_ARTIFACT_ROOT = WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR
DEFAULT_CUTOVER_PROFILE = ''
DEFAULT_CUTOVER_STAGE = 'plan'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run and archive recurring work-tracking master-switch drill snapshots.',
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
    run_id: str = typer.Option(
        DEFAULT_RUN_ID,
        '--run-id',
        help='Optional run id override (default: UTC timestamp).',
    ),
    artifact_root: str = typer.Option(
        DEFAULT_ARTIFACT_ROOT,
        '--artifact-root',
        help='Root directory for per-run drill sub-artifacts.',
    ),
    archive_dir: str = typer.Option(
        DEFAULT_ARCHIVE_DIR,
        '--archive-dir',
        help='Archive directory for timestamped drill reports.',
    ),
    latest_output_json: str = typer.Option(
        DEFAULT_LATEST_OUTPUT_JSON,
        '--latest-output-json',
        help='Stable latest drill report path.',
    ),
    index_file: str = typer.Option(
        DEFAULT_INDEX_FILE,
        '--index-file',
        help='Append-only JSONL index file path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run master-switch drill and archive one snapshot."""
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
        run_id=run_id,
        artifact_root=artifact_root,
        archive_dir=archive_dir,
        latest_output_json=latest_output_json,
        index_file=index_file,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute one drill run and persist snapshot outputs."""
    root = repo_root()
    run_id = _safe_id(str(getattr(args, 'run_id', '') or '').strip() or _utc_stamp())
    primary_provider = str(args.primary_provider)
    resolved_cutover_profile = str(
        args.cutover_profile or mcp_profile_for_provider(primary_provider)
    )
    archive_dir = root / str(args.archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / 'master_switch_drill.{0}.json'.format(run_id)
    run_artifact_dir = '{0}/{1}'.format(str(args.artifact_root).strip('/\\'), run_id)

    drill_args = SimpleNamespace(
        primary_provider=primary_provider,
        secondary_provider=str(args.secondary_provider),
        require_ready=bool(args.require_ready),
        allow_drift=bool(args.allow_drift),
        continue_on_failure=bool(args.continue_on_failure),
        mirror_apply=bool(args.mirror_apply),
        mirror_prune_stale=bool(args.mirror_prune_stale),
        run_cutover_dry_run=bool(args.run_cutover_dry_run),
        cutover_profile=resolved_cutover_profile,
        cutover_stage=str(args.cutover_stage),
        cutover_check_live=bool(args.cutover_check_live),
        cutover_timeout_seconds=int(args.cutover_timeout_seconds),
        cutover_strict_readiness=bool(args.cutover_strict_readiness),
        env_file=str(args.env_file),
        no_env_file=bool(args.no_env_file),
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
        output_json=str(archive_path),
        artifact_dir=run_artifact_dir,
    )
    exit_code = master_switch_drill._run(drill_args)  # noqa: SLF001

    if not archive_path.is_file():
        message = 'Master-switch drill output missing: {0}'.format(archive_path)
        raise RuntimeError(message)

    latest_path = root / str(args.latest_output_json)
    latest_path.parent.mkdir(parents=True, exist_ok=True)
    report_text = read_text(archive_path, encoding='utf-8')
    write_text(latest_path, report_text, encoding='utf-8', newline='\n')

    payload = parse_json_document(report_text)
    summary = payload.get('summary') if isinstance(payload, dict) else {}
    summary = summary if isinstance(summary, dict) else {}

    index_entry = {
        'generated_at': _utc_now(),
        'run_id': run_id,
        'primary_provider': str(payload.get('primary_provider') or args.primary_provider),
        'secondary_provider': str(payload.get('secondary_provider') or args.secondary_provider),
        'status': str(summary.get('status') or ('pass' if int(exit_code) == 0 else 'blocked')),
        'step_count': int(summary.get('step_count') or 0),
        'failed_count': int(summary.get('failed_count') or 0),
        'exit_code': int(exit_code),
        'archive_path': _to_repo_relative(root=root, path=archive_path),
        'latest_path': _to_repo_relative(root=root, path=latest_path),
        'artifact_dir': str(run_artifact_dir).replace('\\', '/'),
    }
    index_path = root / str(args.index_file)
    append_jsonl_mapping(index_path, index_entry, ensure_parent=True)

    emit_line(
        'Master-switch snapshot: status={0} failed={1} archive={2} latest={3}'.format(
            index_entry['status'],
            index_entry['failed_count'],
            archive_path,
            latest_path,
        )
    )
    return int(exit_code)


def _to_repo_relative(*, root: Path, path: Path) -> str:
    """Return path relative to repo root when possible."""
    try:
        return str(path.relative_to(root)).replace('\\', '/')
    except ValueError:
        return str(path)


def _safe_id(value: str) -> str:
    """Normalize run-id into safe token."""
    if not value:
        return 'master-switch'
    chars = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            chars.append(ch)
        else:
            chars.append('_')
    token = ''.join(chars).strip('_')
    return token or 'master-switch'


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
