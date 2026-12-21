"""Tests for di_effect_data.cdc.binlog."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import pytest

from di_effect_data.cdc.binlog import BINLOG_SEQ_MULTIPLIER
from di_effect_data.cdc.binlog import binlog_events_to_cdc
from di_effect_data.io.connectors.files.binlog import read_binlog_source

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


def test_binlog_events_to_cdc_normalizes_rows() -> None:
    events = _sample_binlog_events()
    cdc = binlog_events_to_cdc(events, pk_spec={"orders": "order_id"})
    assert len(cdc) == 2
    assert cdc[0]["pk"] == "1"
    assert cdc[0]["op"] == "c"
    assert cdc[1]["op"] == "u"
    assert cdc[0]["source_seq"] == BINLOG_SEQ_MULTIPLIER + 100
    assert cdc[1]["source_seq"] == BINLOG_SEQ_MULTIPLIER + 120
    assert cdc[0]["ingest_ts"] == "2026-01-02T09:00:01"
    assert cdc[0]["binlog_file"] == "mysql-bin.000001"
    assert cdc[0]["payload"]["order_id"] == 1
    assert "after" not in cdc[0]
    assert "before" not in cdc[0]


@pytest.mark.parametrize("rows", [None, {}, "invalid", [None], [{"after": {"order_id": 1}}, None]])
def test_binlog_events_to_cdc_rejects_malformed_rows(rows: object) -> None:
    event = {
        "event": "write_rows",
        "table": "orders",
        "source_ts": "2026-01-02T09:00:00",
        "ingest_ts": "2026-01-02T09:00:01",
        "rows": rows,
    }
    with pytest.raises(TypeError, match="binlog row"):
        binlog_events_to_cdc([event], pk_spec="order_id")


@pytest.mark.parametrize("rows", [[], ()])
def test_binlog_events_to_cdc_preserves_empty_batches(rows: object) -> None:
    event = {
        "event": "write_rows",
        "table": "orders",
        "source_ts": "2026-01-02T09:00:00",
        "ingest_ts": "2026-01-02T09:00:01",
        "rows": rows,
    }
    assert binlog_events_to_cdc([event], pk_spec="order_id") == []


def test_binlog_record_without_ingest_time_is_refused() -> None:
    event = {
        "event": "write_rows",
        "table": "orders",
        "source_ts": "2026-01-02T09:00:00",
        "rows": [{"after": {"order_id": 1}}],
    }
    with pytest.raises(ValueError, match="binlog event missing ingest_ts"):
        binlog_events_to_cdc([event], pk_spec="order_id")


def test_binlog_events_to_cdc_preserves_tuple_row_order_and_input() -> None:
    event = {
        "event": "delete_rows",
        "table": "orders",
        "source_ts": "2026-01-02T09:00:00",
        "ingest_ts": "2026-01-02T09:01:00",
        "seq": 7,
        "rows": ({"before": {"order_id": 1}}, {"before": {"order_id": 2}}),
    }
    cdc = binlog_events_to_cdc([event], pk_spec="order_id")
    assert [(row["pk"], row["source_seq"], row["op"], row["payload"]) for row in cdc] == [
        ("1", 7, "d", None),
        ("2", 8, "d", None),
    ]
    assert all(row["ingest_ts"] == "2026-01-02T09:01:00" for row in cdc)
    assert event["rows"] == ({"before": {"order_id": 1}}, {"before": {"order_id": 2}})


def test_binlog_source_refuses_partial_batch_from_real_jsonl(tmp_path: Path) -> None:
    path = tmp_path / "binlog.jsonl"
    text = (
        json.dumps(
            {
                "event": "write_rows",
                "table": "orders",
                "source_ts": "2026-01-02T09:00:00",
                "ingest_ts": "2026-01-02T09:00:01",
                "rows": [{"after": {"order_id": 1}}, None],
            }
        )
        + "\n"
    )
    path.write_text(text, encoding="utf-8")
    with pytest.raises(TypeError, match="binlog row 1"):
        read_binlog_source(
            {"source.path": str(path), "source.format": "binlog-jsonl", "source.pk": "order_id"}
        )
    assert path.read_text(encoding="utf-8") == text
