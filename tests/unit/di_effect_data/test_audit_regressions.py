"""Regression tests for the 2026-12-30 repository audit findings in di-effect-data."""

# ============================================================================
# Imports
# ============================================================================

import sqlite3
import threading
from pathlib import Path

import pytest
from attrs import evolve

from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from di_effect_data.cdc.multi_source import build_fused_cdc_payload
from di_effect_data.checkpoints.stores.file import FileCheckpointStore
from di_effect_data.io.connectors.database.duckdb.sink import write_duckdb_sink
from di_effect_data.io.connectors.database.rdbms._sqlite import _write_sqlite_rows
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.landing import land_raw_ods
from di_effect_data.io.streaming.kafka.events import build_kafka_events
from di_effect_data.io.tabular.formats.csv.rows import read_csv_rows
from di_effect_data.metadata.policy.requirements import require_positive_int
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from tests._lakehouse import BARS
from tests._lakehouse import FIRST
from tests._lakehouse import LakeConnection
from tests._lakehouse import hard_rows
from tests._lakehouse import source_rows

# ============================================================================
# Helpers
# ============================================================================


def _fake_duckdb_connection(path: str, module: object = None, **_kwargs: object) -> object:
    return sqlite3.connect(path, isolation_level=None)


class _Message:
    def __init__(self, *, offset: int, timestamp: int, value: bytes = b'{"x":1}') -> None:
        self.value = value
        self.key = b"k1"
        self.topic = "orders"
        self.partition = 0
        self.offset = offset
        self.timestamp = timestamp
        self.headers: list[tuple[str, bytes]] | None = None


# ============================================================================
# Tests
# ============================================================================


def test_cdc_fused_timestamp_past_one_day() -> None:
    payload = build_fused_cdc_payload(
        {"a": [{"id": 1, "updated_at": 1500}]},
        ingest_ts="2026-01-01T00:00:00",
    )
    events = payload["events"]
    assert isinstance(events, list)
    assert events[0]["source_ts"] == "2026-01-02T01:00:00"


def test_duckdb_sink_infers_types_across_rows(tmp_path: Path) -> None:
    database = tmp_path / "t.db"
    metadata = {
        "sink.type": "duckdb",
        "sink.table": "t",
        "sink.database": str(database),
        "sink.mode": "overwrite",
    }
    write_duckdb_sink(
        metadata,
        [{"px": None}, {"px": 1.5}],
        connection_factory=_fake_duckdb_connection,
    )
    write_duckdb_sink(
        metadata,
        [{"px": None}, {"px": 1.5}],
        connection_factory=_fake_duckdb_connection,
    )
    connection = sqlite3.connect(database)
    try:
        types = [row[2] for row in connection.execute("PRAGMA table_info(t)")]
        assert types == ["REAL"]
    finally:
        connection.close()


def test_duckdb_sink_refuses_mismatched_key_sets(tmp_path: Path) -> None:
    database = tmp_path / "t.db"
    with pytest.raises(ValueError, match="one set of keys"):
        write_duckdb_sink(
            {
                "sink.type": "duckdb",
                "sink.table": "t",
                "sink.database": str(database),
                "sink.mode": "overwrite",
            },
            [{"a": 1}, {"b": 2}],
            connection_factory=_fake_duckdb_connection,
        )


def test_duckdb_overwrite_failure_keeps_previous_rows(tmp_path: Path) -> None:
    database = tmp_path / "t.db"
    metadata = {
        "sink.type": "duckdb",
        "sink.table": "t",
        "sink.database": str(database),
        "sink.mode": "overwrite",
    }
    write_duckdb_sink(metadata, [{"a": 1}], connection_factory=_fake_duckdb_connection)
    with pytest.raises(Exception, match="type"):
        write_duckdb_sink(metadata, [{"a": {"bad": 1}}], connection_factory=_fake_duckdb_connection)
    connection = sqlite3.connect(database)
    try:
        assert connection.execute("SELECT a FROM t").fetchall() == [(1,)]
    finally:
        connection.close()


def test_sqlite_overwrite_failure_keeps_previous_rows(tmp_path: Path) -> None:
    database = tmp_path / "orders.db"
    _write_sqlite_rows(str(database), table="orders", rows=[{"a": 1}], mode="overwrite")
    with pytest.raises(Exception, match="type"):
        _write_sqlite_rows(
            str(database), table="orders", rows=[{"a": {"bad": 1}}], mode="overwrite"
        )
    connection = sqlite3.connect(database)
    try:
        assert connection.execute("SELECT a FROM orders").fetchall() == [(1,)]
    finally:
        connection.close()


def test_single_file_checkpoint_store_keeps_concurrent_writers(tmp_path: Path) -> None:
    store = FileCheckpointStore(str(tmp_path / "checkpoint.json"))
    workers = 8
    barrier = threading.Barrier(workers)
    failures: list[BaseException] = []

    def save(index: int) -> None:
        try:
            barrier.wait(timeout=5)
            for _ in range(10):
                store.save(f"k{index}", {"seq": index})
        except BaseException as exc:  # noqa: BLE001
            failures.append(exc)

    threads = [threading.Thread(target=save, args=(index,)) for index in range(workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert not failures
    assert all(store.load(f"k{index}") == {"seq": index} for index in range(workers))


def test_kafka_events_keep_milliseconds_and_sequence() -> None:
    events = build_kafka_events(
        [
            _Message(offset=1, timestamp=1_700_000_000_100),
            _Message(offset=2, timestamp=1_700_000_000_900),
        ]
    )
    assert events[0]["ingest_ts"] == "2023-11-14T22:13:20.100"
    assert events[1]["ingest_ts"] == "2023-11-14T22:13:20.900"
    assert events[0]["source_seq"] != events[1]["source_seq"]


def test_csv_type_inference_keeps_leading_zeros(tmp_path: Path) -> None:
    path = tmp_path / "codes.csv"
    path.write_text("code,amount\n00700,1.5\n000001,2\n", encoding="utf-8")
    rows = read_csv_rows(path, infer_types=True, encoding="utf-8")
    assert rows == [
        {"code": "00700", "amount": 1.5},
        {"code": "000001", "amount": 2},
    ]


@step(name="produce_own", outputs=("ds://curated/a",))
def _produce_own(data: object) -> object:
    return data


@step(name="consume_ext", inputs=("ds://raw/ext",), outputs=("ds://curated/ext",))
def _consume_ext(data: object) -> object:
    return data


def test_data_map_does_not_lend_the_first_spec_metadata() -> None:
    first = (
        pipeline("a_pipeline", metadata={"ownership.team": "team-a"}).steps(_produce_own).build()
    )
    second = (
        pipeline("b_pipeline", metadata={"ownership.team": "team-b"}).steps(_consume_ext).build()
    )
    snapshot = build_data_map_snapshot((first, second), snapshot_time="2026-01-01T00:00:00")
    datasets = {item["id"]: item for item in snapshot["datasets"]}
    assert datasets["ds://raw/ext"]["owner"] == "team-b"


@step(name="split", inputs=("raw",), outputs=("a", "b"))
def _split(rows: list[int]) -> list[int]:
    return rows


@step(name="use_b", inputs=("b",))
def _use_b(rows: list[int]) -> int:
    return len(rows)


def test_multi_output_step_stores_every_output() -> None:
    manager = IOManager()
    manager.register_source("file", lambda _meta: [1, 2])
    spec = (
        pipeline("p")
        .steps(
            extract_step(
                name="extract",
                source={
                    "source.type": "file",
                    "source.path": "/tmp/source",
                    "source.format": "csv",
                },
                outputs=("raw",),
            ),
            _split,
            _use_b,
        )
        .build()
    )
    result = run_pipeline_with_io(spec, manager)
    assert result.datasets["a"] == [1, 2]
    assert result.datasets["b"] == [1, 2]


def test_raw_landing_refuses_duplicate_order_keys() -> None:
    connection = LakeConnection()
    rows = hard_rows(FIRST)
    dataset = evolve(BARS, namespace="raw")
    with pytest.raises(LakeError):
        land_raw_ods(
            connection,
            dataset,
            source_rows([*rows, dict(rows[0])]),
            day=FIRST,
            fingerprint="obj-dup",
        )


def test_require_positive_int_refuses_non_integers() -> None:
    issues: list[object] = []
    require_positive_int({"ttl": -1.5}, issues, key="ttl", message="must be positive")
    require_positive_int({"ttl": "abc"}, issues, key="ttl", message="must be positive")
    require_positive_int({"ttl": 3}, issues, key="ttl", message="must be positive")
    assert len(issues) == 2
