"""Airflow docker-compose helper for pause/trigger/clean operations."""

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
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

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._script_utils import repo_root

DEFAULT_ARTIFACT_FILES = (
    'cdc_checkpoint.json',
    'cdc_watermark.json',
    'a_share_factor_daily.csv',
    'factor_stats.json',
    'quality_snapshot.json',
    'quality_factor.json',
    'snapshot_checkpoint.json',
    'zipper_state.json',
)


def _compose_base(compose_file: Path) -> List[str]:
    return ['docker', 'compose', '-f', str(compose_file), 'exec', '-T', 'airflow', 'airflow']


def _compose_exec_base(compose_file: Path) -> List[str]:
    return ['docker', 'compose', '-f', str(compose_file), 'exec', '-T', 'airflow']


def _run(command: Sequence[str], env: dict) -> int:
    return subprocess.call(list(command), env=env)


def _run_capture(command: Sequence[str], env: dict) -> str:
    result = subprocess.run(
        list(command),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )
    if result.returncode != 0:
        return ''
    return result.stdout.strip()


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


def _read_container_db_url(compose_file: Path, env: dict) -> Optional[str]:
    command = [*_compose_exec_base(compose_file), 'bash', '-lc', 'echo "$AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"']
    output = _run_capture(command, env)
    return output or None


def _parse_wait_states(raw: str) -> List[str]:
    return [state.lower() for state in _parse_states(raw)]


def _parse_artifact_files(raw: str) -> List[str]:
    if not raw:
        return list(DEFAULT_ARTIFACT_FILES)
    return [item for item in _parse_states(raw) if item]


def _normalize_trade_date(raw: str) -> str:
    value = raw.strip()
    if 'T' in value:
        value = value.split('T', 1)[0]
    if ' ' in value:
        value = value.split(' ', 1)[0]
    return value[:10]


def _check_artifacts(
    artifacts_dir: Path,
    logical_date: str,
    expected_files: Sequence[str],
    *,
    mode: str,
) -> List[str]:
    trade_date = _normalize_trade_date(logical_date)
    base_dir = artifacts_dir / trade_date
    if not base_dir.exists():
        return list(expected_files)
    missing = [name for name in expected_files if not (base_dir / name).is_file()]
    if mode == 'any':
        if len(missing) == len(expected_files):
            return missing
        return []
    return missing


def _wait_for_run(
    compose_file: Path,
    env: dict,
    dag_id: str,
    run_id: str,
    *,
    wait_states: Sequence[str],
    timeout_s: int,
    interval_s: int,
) -> str:
    deadline = time.monotonic() + timeout_s
    last_state = 'unknown'
    command = [*_compose_base(compose_file), 'dags', 'list-runs', dag_id, '-o', 'json']
    wait_set = {state.lower() for state in wait_states}
    while time.monotonic() < deadline:
        output = _run_capture(command, env)
        if output:
            try:
                payload = json.loads(output)
            except json.JSONDecodeError:
                payload = []
            if isinstance(payload, dict):
                payload = [payload]
            for item in payload:
                if item.get('run_id') == run_id:
                    state = str(item.get('state') or 'unknown').lower()
                    last_state = state
                    if state in wait_set:
                        return state
                    break
        time.sleep(max(1, interval_s))
    return last_state


def _logical_date_pattern(value: str) -> Tuple[str, bool]:
    raw = value.strip()
    if not raw:
        raise ValueError('logical_date is required when replace is enabled.')
    if len(raw) == 10 and raw[4] == '-' and raw[7] == '-' and 'T' not in raw and ' ' not in raw:
        return raw + '%', True
    return raw, False


def _clean_runs_by_logical_date(
    db_path: Path,
    dag_id: str,
    logical_date: str,
    *,
    dry_run: bool = False,
) -> Tuple[int, List[str]]:
    conn = _ensure_db(db_path)
    cur = conn.cursor()
    pattern, use_like = _logical_date_pattern(logical_date)
    if use_like:
        cur.execute(
            'SELECT id, run_id FROM dag_run WHERE dag_id = ? AND logical_date LIKE ?',
            [dag_id, pattern],
        )
    else:
        cur.execute(
            'SELECT id, run_id FROM dag_run WHERE dag_id = ? AND logical_date = ?',
            [dag_id, pattern],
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


def _clean_runs_via_container(
    compose_file: Path,
    dag_id: str,
    states: Iterable[str],
    *,
    dry_run: bool = False,
    env: dict,
) -> Tuple[int, List[str]]:
    payload = json.dumps({'dag_id': dag_id, 'states': list(states), 'dry_run': dry_run})
    script = f"""
import json
from airflow.utils.session import create_session
from sqlalchemy import bindparam
from sqlalchemy import inspect
from sqlalchemy import text

payload = json.loads({payload!r})
dag_id = payload['dag_id']
states = payload['states']
dry_run = payload['dry_run']


def _tables_with_columns(inspector):
    tables = inspector.get_table_names()
    with_dag_run = []
    with_dag_run_id = []
    for table in tables:
        try:
            cols = {{col['name'] for col in inspector.get_columns(table)}}
        except Exception:
            continue
        if {{'dag_id', 'run_id'}}.issubset(cols):
            with_dag_run.append(table)
        if 'dag_run_id' in cols:
            with_dag_run_id.append(table)
    return with_dag_run, with_dag_run_id


with create_session() as session:
    stmt = text(
        'SELECT id, run_id FROM dag_run WHERE dag_id = :dag_id AND state IN :states'
    ).bindparams(bindparam('states', expanding=True))
    rows = session.execute(stmt, {{'dag_id': dag_id, 'states': states}}).all()
    if not rows:
        print('CLEAN_RESULT=' + json.dumps({{'removed': 0, 'run_ids': []}}))
    else:
        run_ids = [row[1] for row in rows]
        dag_run_ids = [row[0] for row in rows]
        if not dry_run:
            inspector = inspect(session.get_bind())
            with_dag_run, with_dag_run_id = _tables_with_columns(inspector)
            if run_ids:
                for table in with_dag_run:
                    if table == 'dag_run':
                        continue
                    stmt_runs = text(
                        'DELETE FROM ' + table + ' WHERE dag_id = :dag_id AND run_id IN :run_ids'
                    ).bindparams(bindparam('run_ids', expanding=True))
                    session.execute(
                        stmt_runs,
                        {{'dag_id': dag_id, 'run_ids': run_ids}},
                    )
            if dag_run_ids:
                for table in with_dag_run_id:
                    stmt_run_ids = text(
                        'DELETE FROM ' + table + ' WHERE dag_run_id IN :dag_run_ids'
                    ).bindparams(bindparam('dag_run_ids', expanding=True))
                    session.execute(
                        stmt_run_ids,
                        {{'dag_run_ids': dag_run_ids}},
                    )
            stmt_delete = text(
                'DELETE FROM dag_run WHERE dag_id = :dag_id AND run_id IN :run_ids'
            ).bindparams(bindparam('run_ids', expanding=True))
            session.execute(stmt_delete, {{'dag_id': dag_id, 'run_ids': run_ids}})
            session.commit()
        print('CLEAN_RESULT=' + json.dumps({{'removed': len(run_ids), 'run_ids': run_ids}}))
"""
    command = [*_compose_exec_base(compose_file), 'python', '-']
    result = subprocess.run(
        command,
        env=env,
        input=script,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or 'Airflow db cleanup failed.')
    for line in result.stdout.splitlines():
        if line.startswith('CLEAN_RESULT='):
            data = json.loads(line[len('CLEAN_RESULT=') :])
            return int(data.get('removed', 0)), list(data.get('run_ids') or [])
    raise RuntimeError('Airflow db cleanup failed: missing result payload.')


def _clean_runs_by_logical_date_via_container(
    compose_file: Path,
    dag_id: str,
    logical_date: str,
    *,
    dry_run: bool = False,
    env: dict,
) -> Tuple[int, List[str]]:
    payload = json.dumps(
        {'dag_id': dag_id, 'logical_date': logical_date.strip(), 'dry_run': dry_run}
    )
    script = f"""
import json
from airflow.utils import timezone
from airflow.utils.session import create_session
from sqlalchemy import bindparam
from sqlalchemy import inspect
from sqlalchemy import text

payload = json.loads({payload!r})
dag_id = payload['dag_id']
logical_date_raw = payload['logical_date']
dry_run = payload['dry_run']


def _tables_with_columns(inspector):
    tables = inspector.get_table_names()
    with_dag_run = []
    with_dag_run_id = []
    for table in tables:
        try:
            cols = {{col['name'] for col in inspector.get_columns(table)}}
        except Exception:
            continue
        if {{'dag_id', 'run_id'}}.issubset(cols):
            with_dag_run.append(table)
        if 'dag_run_id' in cols:
            with_dag_run_id.append(table)
    return with_dag_run, with_dag_run_id


try:
    logical_date = timezone.parse(logical_date_raw)
except Exception:
    logical_date = logical_date_raw

with create_session() as session:
    stmt = text(
        'SELECT id, run_id FROM dag_run WHERE dag_id = :dag_id AND logical_date = :logical_date'
    )
    rows = session.execute(
        stmt,
        {{'dag_id': dag_id, 'logical_date': logical_date}},
    ).all()
    if not rows:
        print('CLEAN_RESULT=' + json.dumps({{'removed': 0, 'run_ids': []}}))
    else:
        run_ids = [row[1] for row in rows]
        dag_run_ids = [row[0] for row in rows]
        if not dry_run:
            inspector = inspect(session.get_bind())
            with_dag_run, with_dag_run_id = _tables_with_columns(inspector)
            if run_ids:
                for table in with_dag_run:
                    if table == 'dag_run':
                        continue
                    stmt_runs = text(
                        'DELETE FROM ' + table + ' WHERE dag_id = :dag_id AND run_id IN :run_ids'
                    ).bindparams(bindparam('run_ids', expanding=True))
                    session.execute(
                        stmt_runs,
                        {{'dag_id': dag_id, 'run_ids': run_ids}},
                    )
            if dag_run_ids:
                for table in with_dag_run_id:
                    stmt_run_ids = text(
                        'DELETE FROM ' + table + ' WHERE dag_run_id IN :dag_run_ids'
                    ).bindparams(bindparam('dag_run_ids', expanding=True))
                    session.execute(
                        stmt_run_ids,
                        {{'dag_run_ids': dag_run_ids}},
                    )
            stmt_delete = text(
                'DELETE FROM dag_run WHERE dag_id = :dag_id AND run_id IN :run_ids'
            ).bindparams(bindparam('run_ids', expanding=True))
            session.execute(stmt_delete, {{'dag_id': dag_id, 'run_ids': run_ids}})
            session.commit()
        print('CLEAN_RESULT=' + json.dumps({{'removed': len(run_ids), 'run_ids': run_ids}}))
"""
    command = [*_compose_exec_base(compose_file), 'python', '-']
    result = subprocess.run(
        command,
        env=env,
        input=script,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or 'Airflow db cleanup failed.')
    for line in result.stdout.splitlines():
        if line.startswith('CLEAN_RESULT='):
            data = json.loads(line[len('CLEAN_RESULT=') :])
            return int(data.get('removed', 0)), list(data.get('run_ids') or [])
    raise RuntimeError('Airflow db cleanup failed: missing result payload.')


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
    parser.add_argument('--db-url', default='')
    parser.add_argument('--logs-dir', default='var/tools/airflow/logs')
    parser.add_argument('--states', default='failed,queued')
    parser.add_argument('--run-id', default='')
    parser.add_argument('--logical-date', default='')
    parser.add_argument('--conf', default='')
    parser.add_argument('--replace', action='store_true')
    parser.add_argument('--wait', action='store_true')
    parser.add_argument('--wait-states', default='success,failed')
    parser.add_argument('--wait-timeout', default='900')
    parser.add_argument('--wait-interval', default='5')
    parser.add_argument('--check-artifacts', action='store_true')
    parser.add_argument('--artifacts-dir', default='var/artifacts/e2e/airflow')
    parser.add_argument('--artifacts-files', default='')
    parser.add_argument('--artifacts-mode', default='all')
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
        trigger_args = [*base_args, 'dags', 'trigger', '-r', run_id, args.dag_id]
        logical_date = args.logical_date.strip()
        if args.replace:
            if not logical_date:
                print('logical_date is required when using --replace.', file=sys.stderr)
                return 1
            db_url = args.db_url.strip()
            if not db_url:
                db_url = _read_container_db_url(compose_file, env) or ''
            if db_url and not db_url.startswith('sqlite'):
                removed, run_ids = _clean_runs_by_logical_date_via_container(
                    compose_file,
                    args.dag_id,
                    logical_date,
                    dry_run=False,
                    env=env,
                )
            else:
                db_path = _resolve_path(args.db_path, args.db_path)
                removed, run_ids = _clean_runs_by_logical_date(
                    db_path,
                    args.dag_id,
                    logical_date,
                    dry_run=False,
                )
            if removed:
                print(f'replaced_runs={removed}')
                print('replaced_run_ids=' + ','.join(run_ids))
        if logical_date:
            trigger_args.extend(['-l', logical_date])
        conf = args.conf.strip()
        if conf:
            trigger_args.extend(['-c', conf])
        status = _run(trigger_args, env)
        if status != 0:
            return status
        if args.wait:
            wait_states = _parse_wait_states(args.wait_states)
            try:
                timeout_s = int(args.wait_timeout)
                interval_s = int(args.wait_interval)
            except ValueError:
                print('wait-timeout and wait-interval must be integers.', file=sys.stderr)
                return 1
            final_state = _wait_for_run(
                compose_file,
                env,
                args.dag_id,
                run_id,
                wait_states=wait_states,
                timeout_s=timeout_s,
                interval_s=interval_s,
            )
            print(f'wait_state={final_state}')
            if final_state != 'success':
                return 1
        if args.check_artifacts:
            if not args.wait:
                print('check-artifacts requires --wait.', file=sys.stderr)
                return 1
            if not logical_date:
                print('logical_date is required when check-artifacts is enabled.', file=sys.stderr)
                return 1
            mode = args.artifacts_mode.strip().lower()
            if mode not in ('all', 'any'):
                print('artifacts-mode must be all or any.', file=sys.stderr)
                return 1
            artifacts_dir = _resolve_path(args.artifacts_dir, args.artifacts_dir)
            expected = _parse_artifact_files(args.artifacts_files)
            missing = _check_artifacts(artifacts_dir, logical_date, expected, mode=mode)
            if missing:
                print('missing_artifacts=' + ','.join(missing))
                return 1
        return 0

    states = _parse_states(args.states)
    if not states and not args.skip_runs:
        print('No states specified for cleanup.', file=sys.stderr)
        return 1

    if not args.skip_runs:
        db_url = args.db_url.strip()
        if not db_url:
            db_url = _read_container_db_url(compose_file, env) or ''
        if db_url and not db_url.startswith('sqlite'):
            removed, run_ids = _clean_runs_via_container(
                compose_file,
                args.dag_id,
                states,
                dry_run=args.dry_run,
                env=env,
            )
        else:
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
