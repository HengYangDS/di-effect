"""Maintain autonomy memory databases (retention, pruning, compaction)."""

# ============================================================================
# Imports
# ============================================================================

import sqlite3
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_MEMORY_MAINTENANCE_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_MAINTAIN_AUTONOMY_MEMORY_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/maintain_autonomy_memory.toml')
_PROFILE_PKGDATA_REL = (
    'pkgdata',
    'profiles',
    'automation',
    'maintain_autonomy_memory.toml',
)
_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)
_DEFAULTS = SimpleNamespace(
    autonomy_db_path=str(_PROFILE['defaults']['autonomy_db_path']),
    learning_db_path=str(_PROFILE['defaults']['learning_db_path']),
    autonomy_retention_days=int(_PROFILE['defaults']['autonomy_retention_days']),
    learning_retention_days=int(_PROFILE['defaults']['learning_retention_days']),
    vacuum=bool(_PROFILE['defaults']['vacuum']),
    report_path=str(_PROFILE['defaults']['report_path'] or AUTONOMY_MEMORY_MAINTENANCE_REPORT_JSON),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Maintain autonomy memory retention and compaction.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    autonomy_db_path: str = typer.Option(
        _DEFAULTS.autonomy_db_path,
        '--autonomy-db-path',
        help='Autonomy memory SQLite path.',
    ),
    learning_db_path: str = typer.Option(
        _DEFAULTS.learning_db_path,
        '--learning-db-path',
        help='Learning memory SQLite path.',
    ),
    autonomy_retention_days: int = typer.Option(
        _DEFAULTS.autonomy_retention_days,
        '--autonomy-retention-days',
        min=1,
        help='Retention days for autonomy_memory rows.',
    ),
    learning_retention_days: int = typer.Option(
        _DEFAULTS.learning_retention_days,
        '--learning-retention-days',
        min=1,
        help='Retention days for learning_memory rows.',
    ),
    vacuum: bool = typer.Option(
        _DEFAULTS.vacuum,
        '--vacuum/--no-vacuum',
        help='Run VACUUM after pruning.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Output JSON report path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run memory maintenance cycle."""
    args = prepare_cli_args(
        ctx,
        autonomy_db_path=autonomy_db_path,
        learning_db_path=learning_db_path,
        autonomy_retention_days=autonomy_retention_days,
        learning_retention_days=learning_retention_days,
        vacuum=vacuum,
        report_path=report_path,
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
    """Execute retention + compaction maintenance."""
    root = repo_root()
    autonomy_path = resolve_repo_path(root, str(args.autonomy_db_path))
    learning_path = resolve_repo_path(root, str(args.learning_db_path))
    report_path = resolve_repo_path(root, str(args.report_path))
    autonomy_result = _maintain_db(
        db_path=autonomy_path,
        table='autonomy_memory',
        ts_column='ts',
        retention_days=int(args.autonomy_retention_days),
        vacuum=bool(args.vacuum),
    )
    learning_result = _maintain_db(
        db_path=learning_path,
        table='learning_memory',
        ts_column='ts',
        retention_days=int(args.learning_retention_days),
        vacuum=bool(args.vacuum),
    )
    payload = {
        'generated_at': _utc_now(),
        'autonomy': autonomy_result,
        'learning': learning_result,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document(
        report_path,
        payload,
        indent=2,
        ensure_ascii=True,
        encoding='utf-8',
    )
    emit_line(
        'Memory maintenance complete: autonomy_deleted={0} learning_deleted={1} report={2}'.format(
            int(autonomy_result.get('deleted_rows', 0)),
            int(learning_result.get('deleted_rows', 0)),
            report_path,
        )
    )
    return 0


def _maintain_db(
    *,
    db_path: Path,
    table: str,
    ts_column: str,
    retention_days: int,
    vacuum: bool,
) -> Dict[str, object]:
    """Apply retention pruning to one SQLite table."""
    if not db_path.exists():
        return {
            'db_path': str(db_path),
            'table': table,
            'exists': False,
            'deleted_rows': 0,
            'remaining_rows': 0,
        }
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
    cutoff_text = cutoff.strftime('%Y-%m-%dT%H:%M:%SZ')
    deleted = 0
    remaining = 0
    with sqlite3.connect(str(db_path)) as conn:
        _ensure_table(conn=conn, table=table)
        before = _table_count(conn=conn, table=table)
        conn.execute(
            'DELETE FROM {0} WHERE {1} < ?'.format(table, ts_column),
            (cutoff_text,),
        )
        remaining = _table_count(conn=conn, table=table)
        deleted = before - remaining
        conn.commit()
    if vacuum:
        _vacuum_db(db_path)
    return {
        'db_path': str(db_path),
        'table': table,
        'exists': True,
        'retention_days': retention_days,
        'cutoff': cutoff_text,
        'deleted_rows': deleted,
        'remaining_rows': remaining,
        'vacuum': vacuum,
    }


def _ensure_table(*, conn: sqlite3.Connection, table: str) -> None:
    """Best-effort ensure table exists for maintenance stability."""
    if table == 'autonomy_memory':
        conn.execute(
            'CREATE TABLE IF NOT EXISTS autonomy_memory ('
            'id INTEGER PRIMARY KEY AUTOINCREMENT, '
            'ts TEXT NOT NULL, '
            'cycle_id TEXT NOT NULL, '
            'status TEXT NOT NULL, '
            'payload_json TEXT NOT NULL'
            ')'
        )
        return
    if table == 'learning_memory':
        conn.execute(
            'CREATE TABLE IF NOT EXISTS learning_memory ('
            'id INTEGER PRIMARY KEY AUTOINCREMENT, '
            'ts TEXT NOT NULL, '
            'url TEXT NOT NULL, '
            'host TEXT NOT NULL, '
            'status TEXT NOT NULL, '
            'digest TEXT, '
            'snapshot_path TEXT, '
            'payload_json TEXT NOT NULL'
            ')'
        )


def _table_count(*, conn: sqlite3.Connection, table: str) -> int:
    """Return table row count."""
    return int(conn.execute('SELECT COUNT(*) FROM {0}'.format(table)).fetchone()[0])


def _vacuum_db(db_path: Path) -> None:
    """Run SQLite VACUUM outside any active transaction."""
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute('VACUUM')
        conn.commit()


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
