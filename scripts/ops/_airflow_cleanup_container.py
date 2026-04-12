"""Airflow cleanup logic executed inside the container.

Responsibility: Remove dag_run-linked rows for targeted cleanup modes.
Usage: Invoked by scripts/ops/airflow_ops.py via container exec.
Boundary: Runs inside the Airflow container; no host filesystem IO.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
import sys
from typing import Iterable
from typing import List
from typing import Sequence
from typing import Tuple

from airflow.utils import timezone
from airflow.utils.session import create_session
from sqlalchemy import bindparam
from sqlalchemy import column
from sqlalchemy import delete
from sqlalchemy import inspect
from sqlalchemy import select
from sqlalchemy import table
from sqlalchemy.exc import SQLAlchemyError

from di_effect_stdlib.config.loaders.files import dump_json_mapping

# ============================================================================
# Config
# ============================================================================

_PAYLOAD_ENV = 'DI_EFFECT_AIRFLOW_PAYLOAD'
_TABLE_PATTERN = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')

# ============================================================================
# Helpers
# ============================================================================


def _load_payload() -> dict:
    """Load JSON payload from the environment."""
    raw = os.environ.get(_PAYLOAD_ENV, '')
    if not raw:
        raise RuntimeError('missing payload: set DI_EFFECT_AIRFLOW_PAYLOAD')
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError('invalid payload json') from exc
    if not isinstance(payload, dict):
        raise TypeError('payload must be a mapping')
    return payload


def _normalize_table_name(value: str) -> str:
    """Normalize table name for SQLAlchemy table() usage."""
    if not value:
        return ''
    if not _TABLE_PATTERN.match(value):
        return ''
    return value


def _tables_with_columns(inspector) -> Tuple[List[str], List[str]]:
    """Return tables with dag_run foreign keys."""
    tables = inspector.get_table_names()
    with_dag_run = []
    with_dag_run_id = []
    for table_name in tables:
        normalized = _normalize_table_name(table_name)
        if not normalized:
            continue
        try:
            cols = {col['name'] for col in inspector.get_columns(normalized)}
        except (KeyError, SQLAlchemyError, TypeError, ValueError):
            continue
        if {'dag_id', 'run_id'}.issubset(cols):
            with_dag_run.append(normalized)
        if 'dag_run_id' in cols:
            with_dag_run_id.append(normalized)
    return with_dag_run, with_dag_run_id


def _dag_run_table():
    """Return SQLAlchemy table for dag_run."""
    return table(
        'dag_run',
        column('id'),
        column('run_id'),
        column('dag_id'),
        column('state'),
        column('logical_date'),
    )


def _select_runs_by_states(session, dag_id: str, states: Sequence[str]):
    """Select run ids by states."""
    dag_run = _dag_run_table()
    stmt = select(dag_run.c.id, dag_run.c.run_id).where(
        dag_run.c.dag_id == bindparam('dag_id'),
        dag_run.c.state.in_(bindparam('states', expanding=True)),
    )
    return session.execute(stmt, {'dag_id': dag_id, 'states': list(states)}).all()


def _select_runs_by_logical_date(session, dag_id: str, logical_date):
    """Select run ids by logical date."""
    dag_run = _dag_run_table()
    stmt = select(dag_run.c.id, dag_run.c.run_id).where(
        dag_run.c.dag_id == bindparam('dag_id'),
        dag_run.c.logical_date == bindparam('logical_date'),
    )
    return session.execute(
        stmt,
        {'dag_id': dag_id, 'logical_date': logical_date},
    ).all()


def _delete_with_dag_run(
    session,
    table_name: str,
    dag_id: str,
    run_ids: Sequence[str],
) -> None:
    """Delete rows by dag_id and run_id."""
    target = table(table_name, column('dag_id'), column('run_id'))
    stmt = delete(target).where(
        target.c.dag_id == bindparam('dag_id'),
        target.c.run_id.in_(bindparam('run_ids', expanding=True)),
    )
    session.execute(stmt, {'dag_id': dag_id, 'run_ids': list(run_ids)})


def _delete_with_dag_run_id(
    session,
    table_name: str,
    dag_run_ids: Sequence[str],
) -> None:
    """Delete rows by dag_run_id."""
    target = table(table_name, column('dag_run_id'))
    stmt = delete(target).where(
        target.c.dag_run_id.in_(bindparam('dag_run_ids', expanding=True)),
    )
    session.execute(stmt, {'dag_run_ids': list(dag_run_ids)})


def _delete_dag_runs(session, dag_id: str, run_ids: Sequence[str]) -> None:
    """Delete dag_run rows for selected run ids."""
    dag_run = _dag_run_table()
    stmt = delete(dag_run).where(
        dag_run.c.dag_id == bindparam('dag_id'),
        dag_run.c.run_id.in_(bindparam('run_ids', expanding=True)),
    )
    session.execute(stmt, {'dag_id': dag_id, 'run_ids': list(run_ids)})


def _normalize_states(states: Iterable[object]) -> List[str]:
    """Normalize state list."""
    normalized: List[str] = []
    for item in states:
        value = str(item).strip()
        if value:
            normalized.append(value)
    return normalized


def _parse_logical_date(value: str):
    """Parse logical date using Airflow utilities."""
    try:
        return timezone.parse(value)
    except (TypeError, ValueError):
        return value


def _select_runs(session, payload: dict, dag_id: str):
    """Select run rows based on payload mode."""
    mode = str(payload.get('mode') or 'states').strip()
    if mode == 'states':
        states = _normalize_states(payload.get('states') or [])
        if not states:
            return []
        return _select_runs_by_states(session, dag_id, states)
    if mode == 'logical_date':
        logical_date_raw = str(payload.get('logical_date') or '').strip()
        if not logical_date_raw:
            raise ValueError('logical_date is required')
        logical_date = _parse_logical_date(logical_date_raw)
        return _select_runs_by_logical_date(session, dag_id, logical_date)
    raise ValueError(f'unsupported cleanup mode: {mode}')


def _split_run_ids(rows: Sequence[Tuple[object, object]]) -> Tuple[List[str], List[str]]:
    """Split run ids and dag_run ids from result rows."""
    run_ids = [row[1] for row in rows]
    dag_run_ids = [row[0] for row in rows]
    return run_ids, dag_run_ids


def _delete_related_rows(
    session,
    dag_id: str,
    run_ids: Sequence[str],
    dag_run_ids: Sequence[str],
) -> None:
    """Delete related rows for dag_run references."""
    inspector = inspect(session.get_bind())
    with_dag_run, with_dag_run_id = _tables_with_columns(inspector)

    if run_ids:
        for table_name in with_dag_run:
            if table_name == 'dag_run':
                continue
            _delete_with_dag_run(session, table_name, dag_id, run_ids)

    if dag_run_ids:
        for table_name in with_dag_run_id:
            _delete_with_dag_run_id(session, table_name, dag_run_ids)

    _delete_dag_runs(session, dag_id, run_ids)


def _cleanup(payload: dict) -> Tuple[int, List[str]]:
    """Run cleanup based on payload."""
    dag_id = str(payload.get('dag_id') or '').strip()
    if not dag_id:
        raise ValueError('dag_id is required')
    dry_run = bool(payload.get('dry_run'))

    with create_session() as session:
        rows = _select_runs(session, payload, dag_id)

        if not rows:
            return 0, []

        run_ids, dag_run_ids = _split_run_ids(rows)

        if dry_run:
            return len(run_ids), run_ids

        _delete_related_rows(session, dag_id, run_ids, dag_run_ids)
        session.commit()
        return len(run_ids), run_ids


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run cleanup entrypoint."""
    try:
        payload = _load_payload()
        removed, run_ids = _cleanup(payload)
    except Exception as exc:
        sys.stderr.write(str(exc) + '\n')
        return 1
    sys.stdout.write(
        'CLEAN_RESULT='
        + dump_json_mapping(
            {'removed': removed, 'run_ids': run_ids},
            indent=None,
            ensure_ascii=True,
            sort_keys=False,
        )
        + '\n'
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
