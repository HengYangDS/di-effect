"""Zipper helpers for the quant daily factor example.

Responsibility: Expand zipper rows and persist zipper state.
Usage: Imported by pipeline and orchestration modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Mapping

from di_effect_data.checkpoints.stores.file import FileCheckpointStore
from examples.quant_scenarios._daily_factor_pipeline.constants import ZIPPER_STATE_KEY
from examples.quant_scenarios._daily_factor_pipeline.types import Row

# ============================================================================
# Private Helpers
# ============================================================================


def _expand_zipper_rows(rows: Iterable[Row]) -> List[Row]:
    """Expand zipper rows."""
    expanded = []
    for row in rows:
        payload = row.get('payload')
        if isinstance(payload, str) and payload:
            data = json.loads(payload)
        elif isinstance(payload, Mapping):
            data = payload
        else:
            data = {}
        entry = dict(row)
        entry['trade_date'] = str(data.get('trade_date', ''))
        entry['symbol'] = str(data.get('symbol', ''))
        entry['open'] = float(data.get('open') or 0.0)
        entry['close'] = float(data.get('close') or 0.0)
        entry['volume'] = int(data.get('volume') or 0)
        expanded.append(entry)
    return expanded


def _load_zipper_state(path: Path) -> List[Row]:
    """Load zipper state."""
    store = FileCheckpointStore(str(path))
    payload = store.load(ZIPPER_STATE_KEY) or {}
    rows = payload.get('rows') or []
    return list(rows)


def _save_zipper_state(path: Path, rows: List[Row], updated_at: str) -> None:
    """Save zipper state."""
    store = FileCheckpointStore(str(path))
    store.save(ZIPPER_STATE_KEY, {'rows': rows, 'updated_at': updated_at})
