"""SQLite bootstrap for the CDC-to-PIT example."""

# ============================================================================
# Imports
# ============================================================================

import json
import sqlite3

from di_effect_adapters.database.sql.builders.statements import build_create_table_sql
from di_effect_adapters.database.sql.builders.statements import build_drop_table_sql
from di_effect_adapters.database.sql.builders.statements import build_insert_sql

# ============================================================================
# Private Helpers
# ============================================================================


def _bootstrap_sqlite(db_path: str) -> None:
    """Bootstrap SQLite."""
    events = [
        {
            'pk': '2026-01-02|600000.SH',
            'op': 'c',
            'source_ts': '2026-01-02T09:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-02T09:00:01',
            'payload': {
                'bar_id': '2026-01-02|600000.SH',
                'symbol': '600000.SH',
                'trade_date': '2026-01-02',
                'close': 10.0,
                'volume': 1_000_000,
            },
        },
        {
            'pk': '2026-01-02|600000.SH',
            'op': 'u',
            'source_ts': '2026-01-02T09:05:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-02T09:05:01',
            'payload': {
                'bar_id': '2026-01-02|600000.SH',
                'symbol': '600000.SH',
                'trade_date': '2026-01-02',
                'close': 10.2,
                'volume': 1_050_000,
            },
        },
        {
            'pk': '2026-01-02|000001.SZ',
            'op': 'c',
            'source_ts': '2026-01-02T10:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-02T10:00:01',
            'payload': {
                'bar_id': '2026-01-02|000001.SZ',
                'symbol': '000001.SZ',
                'trade_date': '2026-01-02',
                'close': 13.5,
                'volume': 900_000,
            },
        },
        {
            'pk': '2026-01-02|000001.SZ',
            'op': 'd',
            'source_ts': '2026-01-02T10:10:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-02T10:10:01',
            'payload': None,
        },
    ]
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(build_drop_table_sql('cdc_events'))
        cursor.execute(
            build_create_table_sql(
                'cdc_events',
                [
                    ('pk', 'TEXT'),
                    ('op', 'TEXT'),
                    ('source_ts', 'TEXT'),
                    ('source_seq', 'INTEGER'),
                    ('ingest_ts', 'TEXT'),
                    ('payload', 'TEXT'),
                ],
            )
        )
        cursor.executemany(
            build_insert_sql(
                'cdc_events',
                ['pk', 'op', 'source_ts', 'source_seq', 'ingest_ts', 'payload'],
            ),
            [
                (
                    event['pk'],
                    event['op'],
                    event['source_ts'],
                    event['source_seq'],
                    event['ingest_ts'],
                    json.dumps(event['payload']) if event['payload'] is not None else None,
                )
                for event in events
            ],
        )
        conn.commit()
