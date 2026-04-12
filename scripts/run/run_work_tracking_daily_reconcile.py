#!/usr/bin/env python
"""Run and archive daily work-tracking dual-track reconcile snapshots.

This script wraps `run_work_tracking_dual_track_reconcile` and adds:
1) timestamped archive output for each run;
2) stable latest report path for dashboards and automation;
3) append-only JSONL index for historical tracking.
"""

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
    WORK_TRACKING_DUAL_TRACK_RECONCILE_DAILY_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_RECONCILE_DAILY_DIR
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_RECONCILE_DAILY_INDEX_JSONL
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from scripts.run import run_work_tracking_dual_track_reconcile as reconcile

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_SOURCE_PROVIDER = default_master_provider()
DEFAULT_TARGET_PROVIDER = default_adapter_provider(DEFAULT_SOURCE_PROVIDER)
DEFAULT_MAX_DIFFS = 200
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_ARCHIVE_DIR = WORK_TRACKING_RECONCILE_DAILY_DIR
DEFAULT_LATEST_OUTPUT_JSON = WORK_TRACKING_DUAL_TRACK_RECONCILE_DAILY_JSON
DEFAULT_INDEX_FILE = WORK_TRACKING_RECONCILE_DAILY_INDEX_JSONL

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run daily dual-track reconcile and archive reports.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    source_provider: str = typer.Option(
        DEFAULT_SOURCE_PROVIDER,
        '--source-provider',
        help='Source provider (usually single-master).',
    ),
    target_provider: str = typer.Option(
        DEFAULT_TARGET_PROVIDER,
        '--target-provider',
        help='Target provider (usually adapter-only mirror).',
    ),
    max_diffs: int = typer.Option(
        DEFAULT_MAX_DIFFS,
        '--max-diffs',
        min=1,
        help='Maximum mismatch rows emitted in report.',
    ),
    exit_on_drift: bool = typer.Option(
        True,
        '--exit-on-drift/--allow-drift',
        help='Return non-zero exit when drift is detected.',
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
    run_id: Optional[str] = typer.Option(
        None,
        '--run-id',
        help='Optional run id override (default: UTC timestamp).',
    ),
    archive_dir: str = typer.Option(
        DEFAULT_ARCHIVE_DIR,
        '--archive-dir',
        help='Archive directory for timestamped reconcile reports.',
    ),
    latest_output_json: str = typer.Option(
        DEFAULT_LATEST_OUTPUT_JSON,
        '--latest-output-json',
        help='Stable latest reconcile report path.',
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
    """Run daily reconcile, archive report, and emit index entry.

    Args:
        ctx (typer.Context): CLI context.
        source_provider (str): Source provider name.
        target_provider (str): Target provider name.
        max_diffs (int): Maximum mismatch rows emitted in report.
        exit_on_drift (bool): Whether to fail process on drift.
        env_file (str): Dotenv file path.
        no_env_file (bool): Skip dotenv overlay.
        use_mcp_auth_token_fallback (bool): Enable MCP token/URL fallback.
        run_id (Optional[str]): Optional run id override.
        archive_dir (str): Archive directory for run snapshots.
        latest_output_json (str): Stable latest report path.
        index_file (str): JSONL index path.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section name.
        log_json (bool): Enable JSON CLI logs.

    Returns:
        int: Process exit code from underlying reconcile execution.
    """
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        source_provider=source_provider,
        target_provider=target_provider,
        max_diffs=max_diffs,
        exit_on_drift=exit_on_drift,
        env_file=env_file,
        no_env_file=no_env_file,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
        run_id=run_id,
        archive_dir=archive_dir,
        latest_output_json=latest_output_json,
        index_file=index_file,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute daily reconcile + archive flow.

    Args:
        args (SimpleNamespace): Normalized CLI arguments.

    Returns:
        int: Underlying reconcile exit code.
    """
    root = repo_root()
    run_id = _safe_id(str(getattr(args, 'run_id', '') or '').strip() or _utc_stamp())

    archive_dir = root / str(args.archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / 'dual_track_reconcile.{0}.json'.format(run_id)

    reconcile_args = SimpleNamespace(
        source_provider=str(args.source_provider),
        target_provider=str(args.target_provider),
        max_diffs=int(args.max_diffs),
        exit_on_drift=bool(args.exit_on_drift),
        output_json=str(archive_path),
        env_file=str(args.env_file),
        no_env_file=bool(args.no_env_file),
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
    )
    exit_code = reconcile._run(reconcile_args)  # noqa: SLF001

    if not archive_path.is_file():
        message = 'Reconcile output missing after run: output_json={0}'.format(archive_path)
        raise RuntimeError(message)

    latest_path = root / str(args.latest_output_json)
    latest_path.parent.mkdir(parents=True, exist_ok=True)
    report_text = read_text(archive_path, encoding='utf-8')
    write_text(latest_path, report_text, encoding='utf-8', newline='\n')

    payload = parse_json_document(report_text)
    summary = payload.get('summary') if isinstance(payload, dict) else {}
    summary = summary if isinstance(summary, dict) else {}
    status = str(summary.get('status') or ('ok' if exit_code == 0 else 'error'))
    drift_count = int(summary.get('drift_count') or 0)

    index_entry = {
        'generated_at': _utc_now(),
        'run_id': run_id,
        'source_provider': str(args.source_provider),
        'target_provider': str(args.target_provider),
        'status': status,
        'drift_count': drift_count,
        'exit_code': int(exit_code),
        'archive_path': _to_repo_relative(root=root, path=archive_path),
        'latest_path': _to_repo_relative(root=root, path=latest_path),
    }
    index_path = root / str(args.index_file)
    append_jsonl_mapping(index_path, index_entry, ensure_parent=True)

    emit_line(
        'Work-tracking daily reconcile: status={0} drift_count={1} archive={2} latest={3}'.format(
            status,
            drift_count,
            archive_path,
            latest_path,
        )
    )
    return int(exit_code)


def _to_repo_relative(*, root: Path, path: Path) -> str:
    """Return path relative to repo root when possible.

    Args:
        root (Path): Repository root.
        path (Path): Target path.

    Returns:
        str: Repository-relative path or absolute fallback string.
    """
    try:
        return str(path.relative_to(root)).replace('\\', '/')
    except ValueError:
        return str(path)


def _safe_id(value: str) -> str:
    """Normalize run-id into a safe token.

    Args:
        value (str): Raw run-id value.

    Returns:
        str: Safe identifier token.
    """
    if not value:
        return 'daily'
    chars = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            chars.append(ch)
        else:
            chars.append('_')
    token = ''.join(chars).strip('_')
    return token or 'daily'


def _utc_now() -> str:
    """Return current UTC timestamp string.

    Returns:
        str: UTC timestamp in ISO-like format.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _utc_stamp() -> str:
    """Return current UTC timestamp token.

    Returns:
        str: UTC timestamp token for filenames.
    """
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: CLI exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
