"""Binlog CDC helpers for canonical data workflows.

Responsibility: Normalize binlog records into CDC event shapes.
Usage: Use to adapt binlog streams for canonical data ingestion flows.
Boundary: Does not connect to databases.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from datetime import timedelta
from pathlib import Path
from typing import cast

from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.config.loaders.formats.jsonl.load import load_jsonl_mappings

# ============================================================================
# Types and Constants
# ============================================================================

BINLOG_SEQ_MULTIPLIER = 1_000_000
_BINLOG_EVENT_MAP = {
    "write_rows": "c",
    "update_rows": "u",
    "delete_rows": "d",
    "insert": "c",
    "update": "u",
    "delete": "d",
}

# ============================================================================
# Definition Bindings
# ============================================================================

_Event = dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def read_binlog_jsonl(path: Path, *, encoding: str = "utf-8") -> list[Mapping[str, object]]:
    """Read JSONL binlog records from a file."""
    return list(load_jsonl_mappings(path, encoding=encoding))


def binlog_events_to_cdc(
    events: Iterable[Mapping[str, object]],
    *,
    pk_spec: object,
    ingest_lag_s: int = 1,
    seq_multiplier: int = BINLOG_SEQ_MULTIPLIER,
) -> list[_Event]:
    """Normalize binlog row events into CDC events."""
    output: list[_Event] = []
    for event in events:
        event_type = event.get("event") or event.get("type")
        if not event_type:
            raise ValueError("binlog event missing event/type")
        op = _BINLOG_EVENT_MAP.get(str(event_type).strip().lower())
        if op is None:
            raise ValueError(f"Unsupported binlog event: {event_type}")
        table = event.get("table")
        if table is None:
            raise ValueError("binlog event missing table")
        table_name = normalize_non_empty_str(table, field="binlog table")
        pk_fields = _resolve_pk_fields(pk_spec, table_name)
        source_ts = _resolve_source_ts(event)
        ingest_ts = _resolve_ingest_ts(event, source_ts=source_ts, ingest_lag_s=ingest_lag_s)
        base_seq = _resolve_base_seq(event, multiplier=seq_multiplier)
        for idx, row in enumerate(_require_binlog_rows(event.get("rows"))):
            after = row.get("after")
            before = row.get("before")
            if isinstance(after, Mapping):
                pk_source = cast("Mapping[str, object]", after)
            elif isinstance(before, Mapping):
                pk_source = cast("Mapping[str, object]", before)
            else:
                pk_source = None
            if pk_source is None:
                raise ValueError("binlog row missing primary key payload")
            output.append(
                {
                    "pk": _build_pk(pk_source, pk_fields),
                    "op": op,
                    "source_ts": source_ts,
                    "source_seq": base_seq + idx,
                    "ingest_ts": ingest_ts,
                    "payload": (
                        dict(cast("Mapping[str, object]", after))
                        if isinstance(after, Mapping)
                        else None
                    ),
                    "table": table_name,
                    "log_pos": event.get("log_pos"),
                    "binlog_file": event.get("binlog_file"),
                    "server_id": event.get("server_id"),
                    "gtid": event.get("gtid"),
                }
            )
    return output


# ============================================================================
# Private Helpers
# ============================================================================


def _require_binlog_rows(value: object) -> Sequence[Mapping[str, object]]:
    """Require a complete row batch without discarding malformed entries."""
    if not isinstance(value, (list, tuple)):
        raise TypeError("binlog rows must be a list or tuple")
    for idx, row in enumerate(value):
        if not isinstance(row, Mapping):
            raise TypeError(f"binlog row {idx} must be a mapping")
    return cast("Sequence[Mapping[str, object]]", value)


def _parse_ts(value: str) -> datetime:
    """Parse ts."""
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=UTC)


def _shift_ts(value: str, seconds: int) -> str:
    """Shift timestamp."""
    return (_parse_ts(value) + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%S")


def _resolve_source_ts(event: Mapping[str, object]) -> str:
    """Resolve source ts."""
    value = event.get("source_ts")
    if value:
        return str(value)
    raise ValueError("binlog event missing source_ts")


def _normalize_pk_fields(value: object) -> tuple[str, ...]:
    """Normalize pk fields."""
    fields = value if isinstance(value, (list, tuple)) else (value,)
    return tuple(normalize_non_empty_str(field, field="source.pk") for field in fields)


def _resolve_pk_fields(pk_spec: object, table: str) -> tuple[str, ...]:
    """Resolve pk fields."""
    if pk_spec is None:
        raise ValueError("source.pk is required for binlog")
    if isinstance(pk_spec, Mapping):
        pk_mapping = cast("Mapping[str, object]", pk_spec)
        if table not in pk_mapping:
            raise ValueError(f"binlog event missing pk mapping for table: {table}")
        return _normalize_pk_fields(pk_mapping[table])
    return _normalize_pk_fields(pk_spec)


def _build_pk(row: Mapping[str, object], fields: Sequence[str]) -> str:
    """Build pk."""
    parts = []
    for field in fields:
        if field not in row:
            raise ValueError(f"binlog row missing primary key field: {field}")
        parts.append(str(row[field]))
    return "|".join(parts)


def _binlog_seq(binlog_file: str, log_pos: int, *, multiplier: int) -> int:
    """Return binlog seq."""
    try:
        suffix = binlog_file.rsplit(".", maxsplit=1)[-1]
        file_index = int(suffix)
    except (AttributeError, ValueError) as exc:
        raise ValueError("Invalid binlog_file format") from exc
    return int(multiplier) * file_index + int(log_pos)


def _resolve_base_seq(event: Mapping[str, object], *, multiplier: int) -> int:
    """Resolve base seq."""
    binlog_file = event.get("binlog_file")
    log_pos = event.get("log_pos")
    if binlog_file is not None and log_pos is not None:
        return _binlog_seq(str(binlog_file), normalize_int(log_pos), multiplier=multiplier)
    if "seq" in event:
        return normalize_int(event.get("seq"), default=0)
    return 0


def _resolve_ingest_ts(
    event: Mapping[str, object],
    *,
    source_ts: str,
    ingest_lag_s: int,
) -> str:
    """Resolve ingest ts."""
    ingest_ts = event.get("ingest_ts")
    if ingest_ts:
        return str(ingest_ts)
    if ingest_lag_s <= 0:
        return source_ts
    return _shift_ts(source_ts, ingest_lag_s)
