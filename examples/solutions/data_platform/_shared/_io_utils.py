"""Shared IO helpers for data platform examples."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Iterable
from typing import Mapping

from di_effect_dataeng.csv_utils import write_csv_rows

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'require',
    'resolve_db_path',
    'write_csv',
    'write_json',
    'write_jsonl',
]

# ============================================================================
# Helpers
# ============================================================================


def require(meta: Mapping[str, object], key: str) -> object:
    """Fetch a required metadata key or raise."""
    value = meta.get(key)
    if value in (None, ''):
        raise ValueError(f'{key} is required')
    return value


def resolve_db_path(
    meta: Mapping[str, object],
    prefix: str = 'source',
    *,
    allow_path: bool = False,
) -> str:
    """Resolve a database path from metadata."""
    database = meta.get(f'{prefix}.database')
    if database is None and allow_path:
        database = meta.get(f'{prefix}.path')
    if database is None:
        params = meta.get(f'{prefix}.params')
        if isinstance(params, Mapping):
            database = params.get('database')
            if database is None and allow_path:
                database = params.get('path')
    if database is None:
        if allow_path:
            raise ValueError(f'{prefix}.database or {prefix}.path is required')
        raise ValueError(f'{prefix}.database is required')
    return str(database)


def write_csv(path: Path, rows: Iterable[Mapping[str, object]]) -> None:
    """Write rows to CSV using row keys as columns."""
    write_csv_rows(path, rows, encoding='utf-8')


def write_json(path: Path, payload: object) -> None:
    """Write JSON payload with indentation."""
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')


def write_jsonl(path: Path, rows: Iterable[Mapping[str, object]]) -> None:
    """Write JSONL payload."""
    with path.open('w', encoding='utf-8') as handle:
        for row in rows:
            handle.write(json.dumps(row))
            handle.write('\n')
