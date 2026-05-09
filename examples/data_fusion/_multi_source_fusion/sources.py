"""Source data builders for the multi-source fusion example."""

# ============================================================================
# Imports
# ============================================================================

import sqlite3
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_adapters.database.sql.builders.statements import build_create_table_sql
from di_effect_adapters.database.sql.builders.statements import build_drop_table_sql
from di_effect_adapters.database.sql.builders.statements import build_insert_sql
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from examples.data_fusion._multi_source_fusion.types import Row

# ============================================================================
# Types and Constants
# ============================================================================

FAKER = optional('faker')

# ============================================================================
# Private Helpers
# ============================================================================


def _build_faker(seed: int = 42) -> Optional[object]:
    """Build faker."""
    if not optional_available(FAKER):
        return None
    faker_module = FAKER.require('faker')
    fake = faker_module.Faker()
    fake.seed_instance(seed)
    return fake


def _build_source_rows() -> Tuple[List[Row], List[Row], bool]:
    """Build source rows."""
    fake = _build_faker()
    trade_date = '2026-01-02'
    vendor_a = fake.company() if fake else 'vendor-a'
    vendor_b = fake.company() if fake else 'vendor-b'
    rdbms_rows = [
        {
            'bar_id': f'{trade_date}|600000.SH',
            'symbol': '600000.SH',
            'trade_date': trade_date,
            'open': 10.0,
            'close': 10.2,
            'volume': 1_200_000,
            'updated_at': 100,
            'source': 'rdbms',
            'vendor': vendor_a,
        },
        {
            'bar_id': f'{trade_date}|000001.SZ',
            'symbol': '000001.SZ',
            'trade_date': trade_date,
            'open': 13.0,
            'close': 13.4,
            'volume': 900_000,
            'updated_at': 120,
            'source': 'rdbms',
            'vendor': vendor_a,
        },
    ]
    csv_rows = [
        {
            'bar_id': f'{trade_date}|000001.SZ',
            'symbol': '000001.SZ',
            'trade_date': trade_date,
            'open': 13.0,
            'close': 13.6,
            'volume': 910_000,
            'updated_at': 180,
            'source': 'csv',
            'vendor': vendor_b,
        },
        {
            'bar_id': f'{trade_date}|000002.SZ',
            'symbol': '000002.SZ',
            'trade_date': trade_date,
            'open': 8.8,
            'close': 8.9,
            'volume': 500_000,
            'updated_at': 140,
            'source': 'csv',
            'vendor': vendor_b,
        },
    ]
    return rdbms_rows, csv_rows, fake is not None


def _bootstrap_sqlite(db_path: str, rows: Iterable[Row]) -> None:
    """Bootstrap SQLite."""
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(build_drop_table_sql('daily_bars'))
        cursor.execute(
            build_create_table_sql(
                'daily_bars',
                [
                    ('bar_id', 'TEXT'),
                    ('symbol', 'TEXT'),
                    ('trade_date', 'TEXT'),
                    ('open', 'REAL'),
                    ('close', 'REAL'),
                    ('volume', 'INTEGER'),
                    ('updated_at', 'INTEGER'),
                    ('source', 'TEXT'),
                    ('vendor', 'TEXT'),
                ],
            )
        )
        cursor.executemany(
            build_insert_sql(
                'daily_bars',
                [
                    'bar_id',
                    'symbol',
                    'trade_date',
                    'open',
                    'close',
                    'volume',
                    'updated_at',
                    'source',
                    'vendor',
                ],
            ),
            [
                (
                    str(row['bar_id']),
                    str(row['symbol']),
                    str(row['trade_date']),
                    float(row['open']),
                    float(row['close']),
                    int(row['volume']),
                    int(row['updated_at']),
                    str(row['source']),
                    str(row['vendor']),
                )
                for row in rows
            ],
        )
        conn.commit()
