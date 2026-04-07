#!/usr/bin/env python
"""Run and evaluate a work-tracking stability window for cutover hardening.

This script wraps daily reconcile snapshots and turns them into a
window-based acceptance gate:
1) optionally execute one new daily reconcile snapshot;
2) evaluate the most recent N reconcile snapshots;
3) archive/write one stability-window report with pass/blocked verdict.
"""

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
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import write_text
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
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_DUAL_TRACK_RECONCILE_DAILY_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_RECONCILE_DAILY_DIR
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_STABILITY_WINDOW_ARCHIVE_DIR
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_STABILITY_WINDOW_INDEX_NDJSON,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_STABILITY_WINDOW_LATEST_JSON
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from scripts.run import run_work_tracking_daily_reconcile as daily

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_SOURCE_PROVIDER = default_master_provider()
DEFAULT_TARGET_PROVIDER = default_adapter_provider(DEFAULT_SOURCE_PROVIDER)
DEFAULT_REQUIRED_RUNS = 5
DEFAULT_MAX_ALLOWED_DRIFT = 0
DEFAULT_MAX_DIFFS = 200
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL

DEFAULT_DAILY_INDEX_FILE = WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON
DEFAULT_DAILY_ARCHIVE_DIR = WORK_TRACKING_RECONCILE_DAILY_DIR
DEFAULT_DAILY_LATEST_OUTPUT_JSON = WORK_TRACKING_DUAL_TRACK_RECONCILE_DAILY_JSON

DEFAULT_OUTPUT_JSON = WORK_TRACKING_STABILITY_WINDOW_LATEST_JSON
DEFAULT_ARCHIVE_DIR = WORK_TRACKING_STABILITY_WINDOW_ARCHIVE_DIR
DEFAULT_REPORT_INDEX_FILE = WORK_TRACKING_STABILITY_WINDOW_INDEX_NDJSON

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Evaluate recent dual-track reconcile snapshots as a stability window.',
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
        help='Target provider (usually adapter-only mirror).',
    ),
    required_runs: int = typer.Option(
        DEFAULT_REQUIRED_RUNS,
        '--required-runs',
        min=1,
        help='Required number of recent reconcile snapshots in the stability window.',
    ),
    max_allowed_drift: int = typer.Option(
        DEFAULT_MAX_ALLOWED_DRIFT,
        '--max-allowed-drift',
        min=0,
        help='Maximum allowed drift_count per evaluated snapshot.',
    ),
    require_ok_status: bool = typer.Option(
        True,
        '--require-ok-status/--allow-non-ok-status',
        help='Require status=ok for all evaluated snapshots.',
    ),
    run_daily_reconcile: bool = typer.Option(
        True,
        '--run-daily-reconcile/--skip-daily-reconcile',
        help='Run one reconcile snapshot before window evaluation.',
    ),
    daily_exit_on_drift: bool = typer.Option(
        False,
        '--daily-exit-on-drift/--daily-allow-drift',
        help='Enable exit-on-drift for the one-shot daily reconcile execution.',
    ),
    max_diffs: int = typer.Option(
        DEFAULT_MAX_DIFFS,
        '--max-diffs',
        min=1,
        help='Maximum mismatch rows emitted by daily reconcile.',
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
    daily_index_file: str = typer.Option(
        DEFAULT_DAILY_INDEX_FILE,
        '--daily-index-file',
        help='NDJSON index produced by run_work_tracking_daily_reconcile.',
    ),
    daily_archive_dir: str = typer.Option(
        DEFAULT_DAILY_ARCHIVE_DIR,
        '--daily-archive-dir',
        help='Archive directory used by run_work_tracking_daily_reconcile.',
    ),
    daily_latest_output_json: str = typer.Option(
        DEFAULT_DAILY_LATEST_OUTPUT_JSON,
        '--daily-latest-output-json',
        help='Stable latest reconcile report path.',
    ),
    output_json: str = typer.Option(
        DEFAULT_OUTPUT_JSON,
        '--output-json',
        help='Stable latest stability-window report path.',
    ),
    archive_dir: str = typer.Option(
        DEFAULT_ARCHIVE_DIR,
        '--archive-dir',
        help='Archive directory for timestamped stability-window reports.',
    ),
    report_index_file: str = typer.Option(
        DEFAULT_REPORT_INDEX_FILE,
        '--report-index-file',
        help='Append-only NDJSON index for stability-window reports.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run stability-window evaluation and emit report artifacts.

    Args:
        ctx (typer.Context): CLI context.
        source_provider (str): Source provider.
        target_provider (str): Target provider.
        required_runs (int): Required count of recent reconcile snapshots.
        max_allowed_drift (int): Max allowed drift count in each snapshot.
        require_ok_status (bool): Require snapshot status to be ``ok``.
        run_daily_reconcile (bool): Run one reconcile snapshot before evaluation.
        daily_exit_on_drift (bool): Exit-on-drift flag for one-shot reconcile.
        max_diffs (int): Max mismatch rows emitted by reconcile.
        env_file (str): Dotenv file path.
        no_env_file (bool): Skip dotenv overlay.
        use_mcp_auth_token_fallback (bool): Enable MCP token/URL fallback.
        run_id (Optional[str]): Optional run-id.
        daily_index_file (str): Reconcile NDJSON index path.
        daily_archive_dir (str): Reconcile archive directory.
        daily_latest_output_json (str): Reconcile latest output path.
        output_json (str): Stable latest stability-window report path.
        archive_dir (str): Archive dir for stability-window reports.
        report_index_file (str): Stability-window NDJSON index path.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section name.
        log_json (bool): Enable JSON CLI logs.

    Returns:
        int: Process exit code.
    """
    args = SimpleNamespace(
        source_provider=source_provider,
        target_provider=target_provider,
        required_runs=required_runs,
        max_allowed_drift=max_allowed_drift,
        require_ok_status=require_ok_status,
        run_daily_reconcile=run_daily_reconcile,
        daily_exit_on_drift=daily_exit_on_drift,
        max_diffs=max_diffs,
        env_file=env_file,
        no_env_file=no_env_file,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
        run_id=run_id,
        daily_index_file=daily_index_file,
        daily_archive_dir=daily_archive_dir,
        daily_latest_output_json=daily_latest_output_json,
        output_json=output_json,
        archive_dir=archive_dir,
        report_index_file=report_index_file,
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
    """Execute stability-window workflow and write JSON artifacts.

    Args:
        args (SimpleNamespace): Normalized CLI arguments.

    Returns:
        int: Process exit code.
    """
    root = repo_root()
    run_id = _safe_id(str(getattr(args, 'run_id', '') or '').strip() or _utc_stamp())

    daily_result = {
        'executed': bool(args.run_daily_reconcile),
        'exit_code': None,
    }
    if bool(args.run_daily_reconcile):
        reconcile_exit = daily._run(  # noqa: SLF001
            SimpleNamespace(
                source_provider=str(args.source_provider),
                target_provider=str(args.target_provider),
                max_diffs=int(args.max_diffs),
                exit_on_drift=bool(args.daily_exit_on_drift),
                env_file=str(args.env_file),
                no_env_file=bool(args.no_env_file),
                use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
                run_id=run_id,
                archive_dir=str(args.daily_archive_dir),
                latest_output_json=str(args.daily_latest_output_json),
                index_file=str(args.daily_index_file),
            )
        )
        daily_result['exit_code'] = int(reconcile_exit)

    reconcile_index_path = root / str(args.daily_index_file)
    index_entries = _load_ndjson_rows(reconcile_index_path)
    evaluation = _evaluate_window(
        index_entries=index_entries,
        required_runs=int(args.required_runs),
        max_allowed_drift=int(args.max_allowed_drift),
        require_ok_status=bool(args.require_ok_status),
    )

    criteria = dict(evaluation.get('criteria') or {})
    criteria['daily_run_ok'] = (
        not bool(args.run_daily_reconcile) or int(daily_result.get('exit_code') or 0) == 0
    )
    evaluation['criteria'] = criteria
    failed_criteria = [name for name, ok in criteria.items() if not bool(ok)]
    status = 'pass' if not failed_criteria else 'blocked'

    summary = {
        'status': status,
        'required_runs': int(args.required_runs),
        'available_runs': int(evaluation.get('available_runs') or 0),
        'evaluated_runs': int(evaluation.get('evaluated_runs') or 0),
        'max_allowed_drift': int(args.max_allowed_drift),
        'peak_drift': int(evaluation.get('peak_drift') or 0),
        'failed_criteria': failed_criteria,
    }
    payload = {
        'generated_at': _utc_now(),
        'run_id': run_id,
        'source_provider': str(args.source_provider),
        'target_provider': str(args.target_provider),
        'inputs': {
            'required_runs': int(args.required_runs),
            'max_allowed_drift': int(args.max_allowed_drift),
            'require_ok_status': bool(args.require_ok_status),
            'run_daily_reconcile': bool(args.run_daily_reconcile),
            'daily_exit_on_drift': bool(args.daily_exit_on_drift),
            'max_diffs': int(args.max_diffs),
            'env_file': str(args.env_file),
            'no_env_file': bool(args.no_env_file),
            'use_mcp_auth_token_fallback': bool(args.use_mcp_auth_token_fallback),
            'daily_index_file': str(args.daily_index_file),
            'daily_archive_dir': str(args.daily_archive_dir),
            'daily_latest_output_json': str(args.daily_latest_output_json),
        },
        'daily_reconcile': daily_result,
        'evaluation': evaluation,
        'summary': summary,
    }

    latest_path = root / str(args.output_json)
    archive_dir = root / str(args.archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / 'stability_window.{0}.json'.format(run_id)
    latest_path.parent.mkdir(parents=True, exist_ok=True)

    report_text = json.dumps(payload, indent=2, ensure_ascii=True) + '\n'
    write_text(archive_path, report_text, encoding='utf-8', newline='\n')
    write_text(latest_path, report_text, encoding='utf-8', newline='\n')

    index_entry = {
        'generated_at': _utc_now(),
        'run_id': run_id,
        'status': status,
        'required_runs': int(args.required_runs),
        'evaluated_runs': int(evaluation.get('evaluated_runs') or 0),
        'peak_drift': int(evaluation.get('peak_drift') or 0),
        'daily_run_ok': bool(criteria.get('daily_run_ok')),
        'exit_code': 0 if status == 'pass' else 1,
        'archive_path': _to_repo_relative(root=root, path=archive_path),
        'latest_path': _to_repo_relative(root=root, path=latest_path),
    }
    report_index_path = root / str(args.report_index_file)
    report_index_path.parent.mkdir(parents=True, exist_ok=True)
    with report_index_path.open('a', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(index_entry, ensure_ascii=True) + '\n')

    emit_line(
        'Work-tracking stability window: status={0} required_runs={1} '
        'evaluated_runs={2} peak_drift={3} report={4}'.format(
            status,
            int(args.required_runs),
            int(evaluation.get('evaluated_runs') or 0),
            int(evaluation.get('peak_drift') or 0),
            latest_path,
        )
    )
    return 0 if status == 'pass' else 1


def _evaluate_window(
    *,
    index_entries: Sequence[Mapping[str, object]],
    required_runs: int,
    max_allowed_drift: int,
    require_ok_status: bool,
) -> Dict[str, object]:
    """Evaluate recent reconcile index entries against window criteria.

    Args:
        index_entries (Sequence[Mapping[str, object]]): Reconcile index rows.
        required_runs (int): Required number of recent rows.
        max_allowed_drift (int): Max drift threshold per row.
        require_ok_status (bool): Require status=ok across evaluated rows.

    Returns:
        Dict[str, object]: Evaluation payload.
    """
    recent = _tail_rows(index_entries, required_runs)
    drifts = [max(0, _safe_int(item.get('drift_count'), default=0)) for item in recent]
    statuses = [str(item.get('status') or '').strip().lower() for item in recent]
    exit_codes = [_safe_int(item.get('exit_code'), default=0) for item in recent]

    criteria = {
        'enough_runs': len(recent) >= int(required_runs),
        'drift_within_limit': all(value <= int(max_allowed_drift) for value in drifts),
        'exit_codes_ok': all(value == 0 for value in exit_codes),
        'status_ok': True,
    }
    if bool(require_ok_status):
        criteria['status_ok'] = all(value == 'ok' for value in statuses)

    return {
        'available_runs': len(index_entries),
        'evaluated_runs': len(recent),
        'recent_entries': recent,
        'peak_drift': max(drifts) if drifts else 0,
        'criteria': criteria,
    }


def _load_ndjson_rows(path: Path) -> List[Dict[str, object]]:
    """Load NDJSON file rows as dictionaries.

    Args:
        path (Path): NDJSON file path.

    Returns:
        List[Dict[str, object]]: Parsed rows.
    """
    if not path.is_file():
        return []
    rows: List[Dict[str, object]] = []
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = str(raw or '').strip()
        if not line:
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            rows.append(parsed)
    return rows


def _tail_rows(rows: Sequence[Mapping[str, object]], count: int) -> List[Dict[str, object]]:
    """Return normalized tail rows from one index sequence.

    Args:
        rows (Sequence[Mapping[str, object]]): Raw index rows.
        count (int): Tail size.

    Returns:
        List[Dict[str, object]]: Normalized tail rows.
    """
    size = max(0, int(count))
    if size == 0:
        return []
    selected = rows[-size:] if len(rows) > size else list(rows)
    output: List[Dict[str, object]] = []
    for item in selected:
        output.append(
            {
                'generated_at': str(item.get('generated_at') or ''),
                'run_id': str(item.get('run_id') or ''),
                'status': str(item.get('status') or ''),
                'drift_count': max(0, _safe_int(item.get('drift_count'), default=0)),
                'exit_code': _safe_int(item.get('exit_code'), default=0),
                'archive_path': str(item.get('archive_path') or ''),
                'latest_path': str(item.get('latest_path') or ''),
            }
        )
    return output


def _safe_int(value: object, *, default: int = 0) -> int:
    """Convert one value into integer with fallback default.

    Args:
        value (object): Raw value.
        default (int): Fallback integer.

    Returns:
        int: Parsed integer or fallback.
    """
    try:
        return int(value)
    except (TypeError, ValueError):
        return int(default)


def _to_repo_relative(*, root: Path, path: Path) -> str:
    """Return path relative to repo root when possible.

    Args:
        root (Path): Repository root.
        path (Path): Target path.

    Returns:
        str: Repository-relative path or absolute fallback.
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
        return 'stability'
    chars = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            chars.append(ch)
        else:
            chars.append('_')
    token = ''.join(chars).strip('_')
    return token or 'stability'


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
