"""Event helpers for the binlog CDC PIT example."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping

from di_effect_data.cdc.state.checkpoint import build_checkpoint
from di_effect_data.cdc.state.zipper import merge_cdc_events
from examples.data_platform.cdc_pit._binlog_realtime.types import Event
from examples.data_platform.cdc_pit._binlog_realtime.types import Row

# ============================================================================
# Private Helpers
# ============================================================================


def _build_binlog_events() -> list[Event]:
    """Build binlog events."""
    return [
        {
            "event": "write_rows",
            "table": "daily_bars",
            "server_id": 11,
            "binlog_file": "mysql-bin.000001",
            "log_pos": 100,
            "source_ts": "2026-01-02T09:00:00",
            "ingest_ts": "2026-01-02T09:00:01",
            "gtid": "uuid:1",
            "rows": [
                {
                    "before": None,
                    "after": {
                        "bar_id": "2026-01-02|600000.SH",
                        "symbol": "600000.SH",
                        "trade_date": "2026-01-02",
                        "close": 10.0,
                        "volume": 1_000_000,
                    },
                }
            ],
        },
        {
            "event": "write_rows",
            "table": "fundamentals",
            "server_id": 11,
            "binlog_file": "mysql-bin.000001",
            "log_pos": 110,
            "source_ts": "2026-01-02T09:02:00",
            "ingest_ts": "2026-01-02T09:02:01",
            "gtid": "uuid:1-1",
            "rows": [
                {
                    "before": None,
                    "after": {
                        "report_id": "2025Q4|600000.SH",
                        "symbol": "600000.SH",
                        "report_date": "2025-12-31",
                        "eps": 1.2,
                        "roe": 0.15,
                    },
                }
            ],
        },
        {
            "event": "update_rows",
            "table": "daily_bars",
            "server_id": 11,
            "binlog_file": "mysql-bin.000001",
            "log_pos": 120,
            "source_ts": "2026-01-02T09:05:00",
            "ingest_ts": "2026-01-02T09:05:01",
            "gtid": "uuid:2",
            "rows": [
                {
                    "before": {
                        "bar_id": "2026-01-02|600000.SH",
                        "symbol": "600000.SH",
                        "trade_date": "2026-01-02",
                        "close": 10.0,
                        "volume": 1_000_000,
                    },
                    "after": {
                        "bar_id": "2026-01-02|600000.SH",
                        "symbol": "600000.SH",
                        "trade_date": "2026-01-02",
                        "close": 10.2,
                        "volume": 1_050_000,
                    },
                }
            ],
        },
        {
            "event": "write_rows",
            "table": "daily_bars",
            "server_id": 11,
            "binlog_file": "mysql-bin.000001",
            "log_pos": 140,
            "source_ts": "2026-01-02T10:00:00",
            "ingest_ts": "2026-01-02T10:00:01",
            "gtid": "uuid:3",
            "rows": [
                {
                    "before": None,
                    "after": {
                        "bar_id": "2026-01-02|000001.SZ",
                        "symbol": "000001.SZ",
                        "trade_date": "2026-01-02",
                        "close": 13.5,
                        "volume": 900_000,
                    },
                }
            ],
        },
        {
            "event": "update_rows",
            "table": "fundamentals",
            "server_id": 11,
            "binlog_file": "mysql-bin.000002",
            "log_pos": 70,
            "source_ts": "2026-01-02T10:05:00",
            "ingest_ts": "2026-01-02T10:05:01",
            "gtid": "uuid:3-1",
            "rows": [
                {
                    "before": {
                        "report_id": "2025Q4|600000.SH",
                        "symbol": "600000.SH",
                        "report_date": "2025-12-31",
                        "eps": 1.2,
                        "roe": 0.15,
                    },
                    "after": {
                        "report_id": "2025Q4|600000.SH",
                        "symbol": "600000.SH",
                        "report_date": "2025-12-31",
                        "eps": 1.25,
                        "roe": 0.16,
                    },
                }
            ],
        },
        {
            "event": "delete_rows",
            "table": "daily_bars",
            "server_id": 11,
            "binlog_file": "mysql-bin.000002",
            "log_pos": 80,
            "source_ts": "2026-01-02T10:10:00",
            "ingest_ts": "2026-01-02T10:10:01",
            "gtid": "uuid:4",
            "rows": [
                {
                    "before": {
                        "bar_id": "2026-01-02|000001.SZ",
                        "symbol": "000001.SZ",
                        "trade_date": "2026-01-02",
                        "close": 13.5,
                        "volume": 900_000,
                    },
                    "after": None,
                }
            ],
        },
    ]


def _filter_table_events(events: Iterable[Event], table: str) -> list[Event]:
    """Filter table events."""
    return [event for event in events if event.get("table") == table]


def _merge_table_events(events: Iterable[Event], table: str) -> dict[str, object]:
    """Merge table events."""
    table_events = _filter_table_events(events, table)
    return {
        "zipper": merge_cdc_events(table_events),
        "checkpoint": build_checkpoint(table_events, table=table),
    }


def _select_zipper(payload: Mapping[str, object]) -> list[Row]:
    """Select zipper."""
    return list(payload.get("zipper") or [])


def _select_checkpoint(payload: Mapping[str, object]) -> dict[str, object]:
    """Select checkpoint."""
    return dict(payload.get("checkpoint") or {})
