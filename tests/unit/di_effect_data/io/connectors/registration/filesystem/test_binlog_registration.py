"""Tests for binlog CDC helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.io.connectors.registration.filesystem.binlog import register_binlog_io
from di_effect_data.io.runtime.manager import IOManager
from tests._json import write_jsonl_documents_file

# ============================================================================
# Private Helpers
# ============================================================================


def _sample_binlog_events() -> object:
    """Sample binlog events."""
    return [
        {
            "event": "write_rows",
            "table": "orders",
            "binlog_file": "mysql-bin.000001",
            "log_pos": 100,
            "source_ts": "2026-01-02T09:00:00",
            "ingest_ts": "2026-01-02T09:00:01",
            "rows": [
                {
                    "before": None,
                    "after": {"order_id": 1, "amount": 10.0},
                }
            ],
        },
        {
            "event": "update_rows",
            "table": "orders",
            "binlog_file": "mysql-bin.000001",
            "log_pos": 120,
            "source_ts": "2026-01-02T09:05:00",
            "ingest_ts": "2026-01-02T09:05:01",
            "rows": [
                {
                    "before": {"order_id": 1, "amount": 10.0},
                    "after": {"order_id": 1, "amount": 12.5},
                }
            ],
        },
    ]


# ============================================================================
# Tests
# ============================================================================


def test_register_binlog_io_reads_jsonl(tmp_path: Path) -> None:
    events = _sample_binlog_events()
    path = tmp_path / "binlog.jsonl"
    write_jsonl_documents_file(path, events)

    manager = IOManager()
    register_binlog_io(manager)
    result = manager.read(
        {
            "source.type": "binlog",
            "source.path": str(path),
            "source.format": "binlog-jsonl",
            "source.pk": {"orders": "order_id"},
        }
    )
    assert len(result) == 2
    assert result[0]["table"] == "orders"
