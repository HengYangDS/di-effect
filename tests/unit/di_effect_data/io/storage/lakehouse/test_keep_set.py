"""Tests for the keep-set expiry job and row-level as_of after expiry."""

# ============================================================================
# Imports
# ============================================================================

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
    def __init__(self, snapshots: list[tuple[object, ...]]) -> None:
        self.snapshots = snapshots
        self.statements: list[tuple[str, object]] = []

    def execute(self, statement: str, parameters: object = None) -> _Cursor:
        self.statements.append((statement, parameters))
        if "FROM lake.snapshots() ORDER BY snapshot_id" in statement:
            return _Cursor(self.snapshots)
        return _Cursor([])

    def expired(self) -> list[str]:
        return [s for s, _ in self.statements if "ducklake_expire_snapshots" in s]


class _RegistryCursor:
    def __init__(self, registry: _Registry) -> None:
        self._registry = registry
        self._rows: list[tuple[object, ...]] = []

    def execute(self, operation: str, parameters: object = None) -> None:
        self._registry.statements.append(operation)
        if "pg_advisory_lock" in operation:
            self._registry.locked += 1
            self._registry.max_locked = max(self._registry.max_locked, self._registry.locked)
        elif "pg_advisory_unlock" in operation:
            self._registry.locked -= 1
        elif operation.startswith("SELECT run_id"):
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
        self.locked = 0
        self.max_locked = 0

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
    lake = _Lake([_snapshot(1, 10), _snapshot(2, 5), _snapshot(3, 0)])
    registry = _Registry([[]])

    result = _run(lake, registry)

    assert result.candidates == (1, 2)  # type: ignore[attr-defined]
    assert result.expired == (1, 2)  # type: ignore[attr-defined]
    assert result.kept == ()  # type: ignore[attr-defined]
    assert lake.expired() == ["CALL ducklake_expire_snapshots('lake', versions => [1, 2])"]
    assert all("older_than" not in statement for statement, _ in lake.statements)
    assert registry.statements[0] == "SELECT pg_advisory_lock(%s)"
    assert registry.statements[-1] == "SELECT pg_advisory_unlock(%s)"
    assert registry.max_locked == 1
    assert registry.locked == 0
    assert any(
        s.startswith(f"CREATE TABLE IF NOT EXISTS lake.main.{AUDIT_TABLE}")
        for s, _ in lake.statements
    )
    rows = _audit_rows(lake)
    assert [row[0] for row in rows] == [1, 2]
    assert rows[0][3] == _NOW
    assert rows[0][4] == "agent:claude"


def test_the_keep_set_keeps_a_pinned_snapshot() -> None:
    lake = _Lake([_snapshot(1, 10), _snapshot(2, 5)])
    registry = _Registry([[(1, "facts", 2, _NOW)]])

    result = _run(lake, registry)

    assert result.kept == (2,)  # type: ignore[attr-defined]
    assert result.expired == (1,)  # type: ignore[attr-defined]
    assert lake.expired() == ["CALL ducklake_expire_snapshots('lake', versions => [1])"]
    assert [row[0] for row in _audit_rows(lake)] == [1]


def test_the_keep_set_rechecks_pins_under_the_lock() -> None:
    lake = _Lake([_snapshot(1, 10), _snapshot(2, 5)])
    registry = _Registry([[], [(1, "facts", 2, _NOW)]])

    result = _run(lake, registry)

    assert registry.reads == 2
    assert result.expired == (1,)  # type: ignore[attr-defined]
    assert result.kept == (2,)  # type: ignore[attr-defined]
    assert registry.max_locked == 1
    assert registry.locked == 0


def test_the_keep_set_exports_changes_for_every_table_to_the_audit_table() -> None:
    changes = [{"table": "curated.bars"}, {"table": "raw.ods"}, {"table": "research.factors"}]
    lake = _Lake([(1, _NOW - timedelta(days=10), 1, changes)])
    registry = _Registry([[]])

    _run(lake, registry)

    rows = _audit_rows(lake)
    assert len(rows) == 1
    text = str(rows[0][2])
    for table in ("curated.bars", "raw.ods", "research.factors"):
        assert table in text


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
    lake = _Lake([_snapshot(1, 10), _snapshot(2, 0)])
    registry = _Registry([[]])

    result = _run(lake, registry)
    assert result.expired == (1,)  # type: ignore[attr-defined]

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
