"""Tests for binlog file IO connectors."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.io.connectors.files.binlog import read_binlog_source
from tests._json import write_jsonl_documents_file

# ============================================================================
# Tests
# ============================================================================


def test_read_binlog_source_basic(tmp_path: Path) -> None:
    binlog_path = tmp_path / "binlog.jsonl"
    event = {
        "event": "write_rows",
        "table": "orders",
        "source_ts": "2026-01-01T00:00:00",
        "ingest_ts": "2026-01-01T00:00:01",
        "rows": [{"after": {"order_id": 1, "amount": 10.0}}],
        "binlog_file": "mysql-bin.000001",
        "log_pos": 100,
    }
    write_jsonl_documents_file(binlog_path, [event])
    events = read_binlog_source(
        {
            "source.path": str(binlog_path),
            "source.format": "jsonl",
            "source.pk": "order_id",
        }
    )
    assert len(events) == 1
    assert events[0]["pk"] == "1"
    assert events[0]["op"] == "c"
    assert events[0]["payload"]["order_id"] == 1
    assert "after" not in events[0]
    assert "before" not in events[0]
