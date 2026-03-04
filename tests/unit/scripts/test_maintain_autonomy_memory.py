"""Tests for scripts.maintenance.maintain_autonomy_memory."""

# ============================================================================
# Imports
# ============================================================================

import sqlite3
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from types import SimpleNamespace

from scripts.maintenance import maintain_autonomy_memory as memory_maintenance

# ============================================================================
# Tests
# ============================================================================


def test_maintain_db_prunes_old_rows(tmp_path):
    db_path = tmp_path / 'autonomy.sqlite'
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            'CREATE TABLE autonomy_memory ('
            'id INTEGER PRIMARY KEY AUTOINCREMENT, '
            'ts TEXT NOT NULL, '
            'cycle_id TEXT NOT NULL, '
            'status TEXT NOT NULL, '
            'payload_json TEXT NOT NULL'
            ')'
        )
        old_ts = (datetime.now(timezone.utc) - timedelta(days=40)).strftime('%Y-%m-%dT%H:%M:%SZ')
        new_ts = (datetime.now(timezone.utc) - timedelta(days=2)).strftime('%Y-%m-%dT%H:%M:%SZ')
        conn.execute(
            'INSERT INTO autonomy_memory (ts, cycle_id, status, payload_json) VALUES (?, ?, ?, ?)',
            (old_ts, 'old', 'ok', '{}'),
        )
        conn.execute(
            'INSERT INTO autonomy_memory (ts, cycle_id, status, payload_json) VALUES (?, ?, ?, ?)',
            (new_ts, 'new', 'ok', '{}'),
        )
        conn.commit()

    result = memory_maintenance._maintain_db(  # noqa: SLF001
        db_path=db_path,
        table='autonomy_memory',
        ts_column='ts',
        retention_days=30,
        vacuum=False,
    )
    assert int(result['deleted_rows']) == 1
    assert int(result['remaining_rows']) == 1


def test_run_writes_report(monkeypatch, tmp_path):
    monkeypatch.setattr(memory_maintenance, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        autonomy_db_path='var/tools/autonomy/memory/autonomy_memory.sqlite',
        learning_db_path='var/tools/autonomy/memory/learning_memory.sqlite',
        autonomy_retention_days=30,
        learning_retention_days=30,
        vacuum=False,
        report_path='var/artifacts/autonomy/memory_maintenance_report.json',
    )
    code = memory_maintenance._run(args)  # noqa: SLF001
    assert code == 0
    report_path = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'memory_maintenance_report.json'
    assert report_path.exists()


def test_maintain_db_supports_vacuum_true(tmp_path):
    db_path = tmp_path / 'learning.sqlite'
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            'CREATE TABLE learning_memory ('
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
        ts = (datetime.now(timezone.utc) - timedelta(days=10)).strftime('%Y-%m-%dT%H:%M:%SZ')
        conn.execute(
            'INSERT INTO learning_memory (ts, url, host, status, digest, snapshot_path, payload_json) '
            'VALUES (?, ?, ?, ?, ?, ?, ?)',
            (ts, 'https://example.com', 'example.com', 'ok', None, None, '{}'),
        )
        conn.commit()
    result = memory_maintenance._maintain_db(  # noqa: SLF001
        db_path=db_path,
        table='learning_memory',
        ts_column='ts',
        retention_days=5,
        vacuum=True,
    )
    assert int(result['deleted_rows']) == 1
