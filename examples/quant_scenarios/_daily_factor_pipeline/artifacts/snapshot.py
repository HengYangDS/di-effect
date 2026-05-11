"""Snapshot and CDC helpers for the quant daily factor example.

Responsibility: Build synthetic snapshots and derive CDC events.
Usage: Imported by pipeline, orchestration, and tests.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

import random
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from examples.quant_scenarios._daily_factor_pipeline.runtime import _ts_for
from examples.quant_scenarios._daily_factor_pipeline.types import Event
from examples.quant_scenarios._daily_factor_pipeline.types import Row

# ============================================================================
# Types and Constants
# ============================================================================

FAKER = optional('faker')

# ============================================================================
# Private Helpers
# ============================================================================


def _build_symbols() -> List[str]:
    """Build symbols."""
    return [
        '600000.SH',
        '000001.SZ',
        '000300.SH',
        '600519.SH',
        '300750.SZ',
    ]


def _build_faker(seed: int = 42) -> object:
    """Build faker."""
    if not optional_available(FAKER):
        return None
    faker_module = FAKER.require('faker')
    fake = faker_module.Faker()
    fake.seed_instance(seed)
    return fake


def _build_snapshot(
    trade_date: str,
    symbols: Sequence[str],
    *,
    seed: int,
) -> List[Row]:
    """Build snapshot."""
    rng = random.Random(seed)
    fake = _build_faker(seed)
    rows: List[Row] = []
    for symbol in symbols:
        base_price = rng.uniform(8, 120)
        open_price = round(base_price, 3)
        close_price = round(base_price * (1 + rng.uniform(-0.03, 0.03)), 3)
        volume = rng.randint(500_000, 5_000_000)
        rows.append(
            {
                'trade_date': trade_date,
                'symbol': symbol,
                'open': open_price,
                'close': close_price,
                'volume': volume,
                'updated_at': _ts_for(trade_date, 0),
                'note': fake.company() if fake else 'seeded',
            }
        )
    return rows


def _apply_overwrites(
    rows: List[Row],
    *,
    seed: int,
) -> List[Row]:
    """Apply overwrites."""
    rng = random.Random(seed)
    updated = []
    for idx, row in enumerate(rows):
        new_row = dict(row)
        if idx % 2 == 0:
            delta = rng.uniform(-0.01, 0.01)
            new_row['close'] = round(float(new_row['close']) * (1 + delta), 3)
            new_row['volume'] = int(new_row['volume']) + rng.randint(10_000, 50_000)
            new_row['updated_at'] = _ts_for(str(new_row['trade_date']), 5)
        updated.append(new_row)
    updated.append(
        {
            'trade_date': rows[0]['trade_date'],
            'symbol': '688001.SH',
            'open': 55.2,
            'close': 56.1,
            'volume': 760_000,
            'updated_at': _ts_for(str(rows[0]['trade_date']), 7),
            'note': 'new',
        }
    )
    return updated


def _row_signature(row: Mapping[str, object]) -> Tuple[object, ...]:
    """Build row signature."""
    return (
        row.get('open'),
        row.get('close'),
        row.get('volume'),
    )


def _snapshot_map(rows: Iterable[Row]) -> Dict[str, Row]:
    """Build snapshot map."""
    mapped = {}
    for row in rows:
        key = f'{row.get("trade_date")}|{row.get("symbol")}'
        mapped[key] = row
    return mapped


def _build_cdc_events(
    prev_rows: Iterable[Row],
    current_rows: Iterable[Row],
    *,
    table: str,
) -> List[Event]:
    """Build cdc events."""
    prev_map = _snapshot_map(prev_rows)
    curr_map = _snapshot_map(current_rows)
    events: List[Event] = []
    seq = 0

    for key in sorted(curr_map):
        current = curr_map[key]
        prev = prev_map.get(key)
        if prev is None:
            op = 'c'
        elif _row_signature(prev) != _row_signature(current):
            op = 'u'
        else:
            continue
        seq += 1
        source_ts = str(current.get('updated_at') or current.get('trade_date'))
        events.append(
            {
                'pk': key,
                'op': op,
                'source_ts': source_ts,
                'source_seq': seq,
                'ingest_ts': _shift_ts(source_ts, 1),
                'payload': dict(current),
                'table': table,
            }
        )

    for key in sorted(prev_map):
        if key in curr_map:
            continue
        seq += 1
        prev = prev_map[key]
        source_ts = str(prev.get('updated_at') or prev.get('trade_date'))
        events.append(
            {
                'pk': key,
                'op': 'd',
                'source_ts': source_ts,
                'source_seq': seq,
                'ingest_ts': _shift_ts(source_ts, 1),
                'payload': None,
                'table': table,
            }
        )

    return events


def _shift_ts(value: str, seconds: int) -> str:
    """Shift timestamp."""
    shifted = datetime.strptime(value, '%Y-%m-%dT%H:%M:%S').replace(
        tzinfo=timezone.utc
    ) + timedelta(seconds=seconds)
    return shifted.strftime('%Y-%m-%dT%H:%M:%S')
