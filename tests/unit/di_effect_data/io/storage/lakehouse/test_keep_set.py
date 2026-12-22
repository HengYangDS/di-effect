"""Tests for the keep-set expiry job and row-level as_of after expiry."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from datetime import UTC
from datetime import datetime
from datetime import timedelta

import pytest

from di_effect_data.cdc.state.claims import as_of_view
from di_effect_data.cdc.state.claims import build_claims
from di_effect_data.io.storage.lakehouse.keep_set import AUDIT_TABLE
from di_effect_data.io.storage.lakehouse.keep_set import run_keep_set

# ============================================================================
# Test Data
# ============================================================================

_NOW = datetime(2026, 1, 10, 0, 0, tzinfo=UTC)
_WINDOW = timedelta(days=1)
_TABLES = [(1, "curated", "bars"), (2, "raw", "ods"), (3, "research", "factors")]
_VERSIONS = re.compile(r"versions => \[([^\]]*)\]")


def _snapshot(
    snapshot_id: int,
    age_days: int,
    changes: object = "[]",
) -> tuple[int, datetime, int, object]:
    return (snapshot_id, _NOW - timedelta(days=age_days), 1, changes)


# ============================================================================
# Fakes
# ============================================================================


class _Cursor:
    def __init__(self, rows: list[tuple[object, ...]]) -> None:
        self._rows = rows

    def fetchall(self) -> list[tuple[object, ...]]:
        return list(self._rows)

    def fetchone(self) -> tuple[object, ...] | None:
        return self._rows[0] if self._rows else None

    def close(self) -> None:
        return None


class _Lake:
    """A lake double that lists snapshots, resolves table ids and drops expired versions."""

    def __init__(
        self,
        snapshots: list[tuple[object, ...]],
        tables: list[tuple[object, ...]] | None = None,
    ) -> None:
        self.snapshots = list(snapshots)
        self.tables = list(tables if tables is not None else _TABLES)
        self.statements: list[tuple[str, object]] = []

    def execute(self, statement: str, parameters: object = None) -> _Cursor:
        self.statements.append((statement, parameters))
        if "FROM lake.snapshots() ORDER BY snapshot_id" in statement:
            return _Cursor(self.snapshots)
        if "__ducklake_metadata_lake.ducklake_table" in statement:
            return _Cursor([(tid, schema, table) for tid, schema, table in self.tables])
        if "ducklake_expire_snapshots" in statement:
            self._expire(statement)
            return _Cursor([])
        return _Cursor([])

    def _expire(self, statement: str) -> None:
        match = _VERSIONS.search(statement)
        assert match is not None, statement
        wanted = {int(part) for part in match.group(1).split(",") if part.strip()}
        newest = max((int(row[0]) for row in self.snapshots), default=None)
        drop = {snapshot_id for snapshot_id in wanted if snapshot_id != newest}
        self.snapshots = [row for row in self.snapshots if int(row[0]) not in drop]

    def expired(self) -> list[str]:
        return [s for s, _ in self.statements if "ducklake_expire_snapshots" in s]


class _RegistryCursor:
    def __init__(self, registry: _Registry) -> None:
        self._registry = registry
        self._rows: list[tuple[object, ...]] = []

    def execute(self, operation: str, parameters: object = None) -> None:
        self._registry.statements.append(operation)
        if operation.startswith("SELECT run_id"):
            index = self._registry.reads
            self._registry.reads += 1
            pins = self._registry.pin_reads[index] if index < len(self._registry.pin_reads) else []
            self._rows = [(p[0], p[1], p[2], p[3], "run", p[3]) for p in pins]

    def fetchall(self) -> list[tuple[object, ...]]:
        return list(self._rows)

    def close(self) -> None:
        return None


class _Registry:
    def __init__(self, pin_reads: list[list[tuple[object, ...]]]) -> None:
        self.statements: list[str] = []
        self.pin_reads = pin_reads
        self.reads = 0

    def cursor(self) -> _RegistryCursor:
        return _RegistryCursor(self)


def _run(lake: _Lake, registry: _Registry) -> object:
    return run_keep_set(
        lake,
        registry,
        catalog="facts",
        alias="lake",
        now=_NOW,
        older_than=_WINDOW,
        actor="agent:claude",
    )


def _audit_rows(lake: _Lake) -> list[list[object]]:
    return [
        list(params)  # type: ignore[arg-type]
        for statement, params in lake.statements
        if statement.startswith(f"INSERT INTO lake.main.{AUDIT_TABLE}")
    ]


# ============================================================================
# Tests
# ============================================================================


def test_the_keep_set_expires_unpinned_old_snapshots_by_explicit_version() -> None:
    lake = _Lake(
        [
            _snapshot(1, 10, {"tables_inserted_into": ["1"]}),
            _snapshot(2, 5, {"inlined_insert": ["1"]}),
            _snapshot(3, 0),
        ]
    )
    registry = _Registry([[]])

    result = _run(lake, registry)

    assert result.candidates == (1, 2)  # type: ignore[attr-defined]
    assert result.expired == (1, 2)  # type: ignore[attr-defined]
    assert result.kept == ()  # type: ignore[attr-defined]
    assert lake.expired() == ["CALL ducklake_expire_snapshots('lake', versions => [1, 2])"]
    assert all("older_than" not in statement for statement, _ in lake.statements)
    assert registry.statements[0] == "SELECT pg_advisory_xact_lock(%s)"
    assert "CREATE SCHEMA IF NOT EXISTS lake_pin_registry" in registry.statements
    assert not any("pg_advisory_unlock" in statement for statement in registry.statements)
    operations = [statement for statement, _ in lake.statements]
    expire_at = next(i for i, s in enumerate(operations) if "ducklake_expire_snapshots" in s)
    create_at = next(
        i for i, s in enumerate(operations) if s.startswith("CREATE TABLE IF NOT EXISTS")
    )
    insert_at = next(i for i, s in enumerate(operations) if s.startswith("INSERT INTO lake.main"))
    assert expire_at < create_at < insert_at
    rows = _audit_rows(lake)
    assert [row[0] for row in rows] == [1, 2]
    assert rows[0][3] == _NOW
    assert rows[0][4] == "agent:claude"
    assert json.loads(str(rows[0][2])) == {"tables_inserted_into": ["curated.bars"]}


def test_the_keep_set_keeps_a_pinned_snapshot() -> None:
    lake = _Lake([_snapshot(1, 10), _snapshot(2, 5), _snapshot(3, 0)])
    registry = _Registry([[(1, "facts", 2, _NOW)]])

    result = _run(lake, registry)

    assert result.kept == (2,)  # type: ignore[attr-defined]
    assert result.expired == (1,)  # type: ignore[attr-defined]
    assert lake.expired() == ["CALL ducklake_expire_snapshots('lake', versions => [1])"]
    assert [row[0] for row in _audit_rows(lake)] == [1]


def test_the_keep_set_keeps_the_newest_snapshot() -> None:
    lake = _Lake([_snapshot(1, 10), _snapshot(2, 5)])
    registry = _Registry([[]])

    result = _run(lake, registry)

    assert result.candidates == (1,)  # type: ignore[attr-defined]
    assert result.expired == (1,)  # type: ignore[attr-defined]
    assert result.kept == ()  # type: ignore[attr-defined]
    assert lake.expired() == ["CALL ducklake_expire_snapshots('lake', versions => [1])"]
    assert [row[0] for row in _audit_rows(lake)] == [1]
    assert [int(row[0]) for row in lake.snapshots] == [2]


def test_the_keep_set_rechecks_pins_under_the_lock() -> None:
    lake = _Lake([_snapshot(1, 10), _snapshot(2, 5), _snapshot(3, 0)])
    registry = _Registry([[], [(1, "facts", 2, _NOW)]])

    result = _run(lake, registry)

    assert registry.reads == 2
    assert result.expired == (1,)  # type: ignore[attr-defined]
    assert result.kept == (2,)  # type: ignore[attr-defined]
    assert registry.statements.count("SELECT pg_advisory_xact_lock(%s)") == 1


def test_the_keep_set_exports_changes_for_every_table_to_the_audit_table() -> None:
    changes = {
        "tables_inserted_into": ["1", "2", "3"],
        "tables_altered": ["2"],
        "schemas_created": ["main"],
    }
    lake = _Lake([_snapshot(1, 10, changes), _snapshot(2, 0)])
    registry = _Registry([[]])

    _run(lake, registry)

    rows = _audit_rows(lake)
    assert len(rows) == 1
    text = json.loads(str(rows[0][2]))
    assert text["tables_inserted_into"] == ["curated.bars", "raw.ods", "research.factors"]
    assert text["tables_altered"] == ["raw.ods"]
    assert text["schemas_created"] == ["main"]


def test_row_level_as_of_still_answers_after_expiry() -> None:
    events = [
        {
            "pk": "1",
            "op": "c",
            "source_ts": "2026-01-01T00:00:00",
            "source_seq": 1,
            "ingest_ts": "2026-01-01T00:00:10",
            "payload": {"amount": 10.0},
        },
        {
            "pk": "1",
            "op": "u",
            "source_ts": "2026-01-01T00:02:00",
            "source_seq": 2,
            "ingest_ts": "2026-01-01T00:02:10",
            "payload": {"amount": 15.0},
        },
    ]
    claims = build_claims(events)
    lake = _Lake([_snapshot(1, 10, {"inlined_insert": ["1"]}), _snapshot(2, 0)])
    registry = _Registry([[]])

    result = _run(lake, registry)
    assert result.expired == (1,)  # type: ignore[attr-defined]
    assert [int(row[0]) for row in lake.snapshots] == [2]

    early = as_of_view(claims, as_of="2026-01-01T00:01:00")
    later = as_of_view(claims, as_of="2026-01-01T00:03:00")
    assert [row["payload"] for row in early] == ['{"amount": 10.0}']
    assert [row["payload"] for row in later] == ['{"amount": 10.0}', '{"amount": 15.0}']


def test_the_keep_set_refuses_invalid_arguments() -> None:
    lake = _Lake([])
    registry = _Registry([[]])
    with pytest.raises(ValueError, match="older_than"):
        run_keep_set(
            lake,
            registry,
            catalog="facts",
            alias="lake",
            now=_NOW,
            older_than=timedelta(days=-1),
            actor="agent",
        )
    with pytest.raises(ValueError, match="actor"):
        run_keep_set(
            lake, registry, catalog="facts", alias="lake", now=_NOW, older_than=_WINDOW, actor=" "
        )
    with pytest.raises(ValueError, match="catalog"):
        run_keep_set(
            lake,
            registry,
            catalog="bad-name",
            alias="lake",
            now=_NOW,
            older_than=_WINDOW,
            actor="agent",
        )
    assert registry.statements == []
