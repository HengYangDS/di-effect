"""Airflow docker-compose helper for pause/trigger/clean operations."""

import argparse
import os
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import repo_root


def _compose_base(compose_file: Path) -> List[str]:
    return ['docker', 'compose', '-f', str(compose_file), 'exec', '-T', 'airflow', 'airflow']


def _run(command: Sequence[str], env: dict) -> int:
    return subprocess.call(list(command), env=env)


def _parse_states(raw: str) -> List[str]:
    states = []
    for item in raw.split(','):
        value = item.strip()
        if value:
            states.append(value)
    return states


def _resolve_path(path: Optional[str], default_rel: str) -> Path:
    base = repo_root()
    if path:
        return (base / path).resolve()
    return (base / default_rel).resolve()


def _ensure_db(path: Path) -> sqlite3.Connection:
    if not path.exists():
        raise FileNotFoundError(f'Airflow db not found: {path}')
    conn = sqlite3.connect(path)
    conn.execute('PRAGMA foreign_keys = ON')
    conn.execute('PRAGMA busy_timeout = 5000')
    return conn


def _tables_with_columns(cur: sqlite3.Cursor) -> Tuple[List[str], List[str]]:
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cur.fetchall()]
    with_dag_run = []
    with_dag_run_id = []
    for table in tables:
        cur.execute(f'PRAGMA table_info({table})')
        cols = {row[1] for row in cur.fetchall()}
        if {'dag_id', 'run_id'}.issubset(cols):
            with_dag_run.append(table)
        if 'dag_run_id' in cols:
            with_dag_run_id.append(table)
    return with_dag_run, with_dag_run_id


def _clean_runs(
    db_path: Path,
    dag_id: str,
    states: Iterable[str],
    *,
    dry_run: bool = False,
) -> Tuple[int, List[str]]:
    conn = _ensure_db(db_path)
    cur = conn.cursor()
    state_list = list(states)
    placeholders = ','.join('?' for _ in state_list)
    cur.execute(
        f'SELECT id, run_id FROM dag_run WHERE dag_id = ? AND state IN ({placeholders})',
        [dag_id, *state_list],
    )
    rows = cur.fetchall()
    if not rows:
        conn.close()
        return 0, []

    run_ids = [row[1] for row in rows]
    dag_run_ids = [row[0] for row in rows]

    with_dag_run, with_dag_run_id = _tables_with_columns(cur)
    run_placeholders = ','.join('?' for _ in run_ids)
    if not dry_run:
        for table in with_dag_run:
            if table == 'dag_run':
                continue
            cur.execute(
                f'DELETE FROM {table} WHERE dag_id = ? AND run_id IN ({run_placeholders})',
                [dag_id, *run_ids],
            )
        if dag_run_ids:
            dag_run_placeholders = ','.join('?' for _ in dag_run_ids)
            for table in with_dag_run_id:
                cur.execute(
                    f'DELETE FROM {table} WHERE dag_run_id IN ({dag_run_placeholders})',
                    dag_run_ids,
                )
        cur.execute(
            f'DELETE FROM dag_run WHERE dag_id = ? AND run_id IN ({run_placeholders})',
            [dag_id, *run_ids],
        )
        conn.commit()
    conn.close()
    return len(run_ids), run_ids


def _clean_logs(logs_dir: Path, dag_id: str, *, dry_run: bool = False) -> bool:
    target = logs_dir / f'dag_id={dag_id}'
    if not target.exists():
        return False
    if not dry_run:
        shutil.rmtree(target)
    return True


def _default_run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')
    return f'manual__{stamp}'


def main() -> int:
    parser = argparse.ArgumentParser(description='Airflow docker-compose operations.')
    parser.add_argument(
        'action',
        choices=('pause', 'unpause', 'trigger', 'clean'),
    )
    parser.add_argument('--dag-id', required=True)
    parser.add_argument('--compose-file', default='tools/airflow/docker-compose.airflow.yml')
    parser.add_argument('--db-path', default='var/tools/airflow/airflow.db')
    parser.add_argument('--logs-dir', default='var/tools/airflow/logs')
    parser.add_argument('--states', default='failed,queued')
    parser.add_argument('--run-id', default='')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--skip-runs', action='store_true')
    parser.add_argument('--skip-logs', action='store_true')
    args = parser.parse_args()

    compose_file = _resolve_path(args.compose_file, args.compose_file)
    env = dict(os.environ)
    base_args = _compose_base(compose_file)

    if args.action in ('pause', 'unpause', 'trigger'):
        if args.action == 'pause':
            return _run([*base_args, 'dags', 'pause', '-y', args.dag_id], env)
        if args.action == 'unpause':
            return _run([*base_args, 'dags', 'unpause', '-y', args.dag_id], env)
        run_id = args.run_id.strip() or _default_run_id()
        return _run([*base_args, 'dags', 'trigger', '-r', run_id, args.dag_id], env)

    states = _parse_states(args.states)
    if not states and not args.skip_runs:
        print('No states specified for cleanup.', file=sys.stderr)
        return 1

    if not args.skip_runs:
        db_path = _resolve_path(args.db_path, args.db_path)
        removed, run_ids = _clean_runs(db_path, args.dag_id, states, dry_run=args.dry_run)
        if removed:
            print(f'removed_runs={removed}')
            print('removed_run_ids=' + ','.join(run_ids))
        else:
            print('no_runs_removed')

    if not args.skip_logs:
        logs_dir = _resolve_path(args.logs_dir, args.logs_dir)
        removed_logs = _clean_logs(logs_dir, args.dag_id, dry_run=args.dry_run)
        print('logs_removed' if removed_logs else 'no_logs_removed')

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
