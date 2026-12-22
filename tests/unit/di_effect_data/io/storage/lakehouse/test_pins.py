"""Tests for the pin registry, its shared advisory lock and fail-closed pinned reads."""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import datetime
from datetime import timedelta

import pytest

from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.pins import PIN_CLASSES
from di_effect_data.io.storage.lakehouse.pins import REGISTRY_COLUMNS
from di_effect_data.io.storage.lakehouse.pins import REGISTRY_DDL
from di_effect_data.io.storage.lakehouse.pins import REGISTRY_LOCK_KEY
from di_effect_data.io.storage.lakehouse.pins import PinnedRead
from di_effect_data.io.storage.lakehouse.pins import PinRow
from di_effect_data.io.storage.lakehouse.pins import acquire_lock
from di_effect_data.io.storage.lakehouse.pins import read_pinned
from di_effect_data.io.storage.lakehouse.pins import register_pins
from di_effect_data.io.storage.lakehouse.pins import release_lock
from di_effect_data.io.storage.lakehouse.pins import release_pins
from di_effect_data.io.storage.lakehouse.pins import require_horizon
from di_effect_data.io.storage.lakehouse.pins import require_pins
from di_effect_data.io.storage.lakehouse.pins import unreleased_pins
from di_effect_data.io.storage.lakehouse.run_manifest import Cut
from di_effect_data.io.storage.lakehouse.run_manifest import CutEntry
from di_effect_data.io.storage.lakehouse.run_manifest import RunManifest
from di_effect_data.io.storage.lakehouse.run_manifest import TableDigest
from di_effect_data.io.storage.lakehouse.run_manifest import table_digest

# ============================================================================
# Test Data
# ============================================================================

_T1 = datetime(2026, 1, 5, 9, 0, tzinfo=UTC)
_T2 = datetime(2026, 1, 5, 10, 0, tzinfo=UTC)
_CREATED = datetime(2026, 1, 5, 9, 1, tzinfo=UTC)


def _cut() -> Cut:
    return Cut((CutEntry("facts", 7, _T1), CutEntry("research", 3, _T2)))


def _manifest() -> RunManifest:
    return RunManifest(
        run_id="run-1",
        cut=_cut(),
        knowledge_cutoff=datetime(2026, 1, 5, 9, 30, tzinfo=UTC),
        rules_as_of=datetime(2026, 1, 5, 8, 0, tzinfo=UTC),
        contract_version="1.0.0",
        read_mode="pinned",
        table_digests=(TableDigest("facts", "curated.bars", table_digest([])),),
        subject="owner",
        actor="agent",
        policy_version="policy-1",
        approval_id="approval-1",
    )


def _pin(catalog: str, snapshot_id: int, commit_ts: datetime) -> PinRow:
    return PinRow(
        run_id="run-1",
        catalog=catalog,
        snapshot_id=snapshot_id,
        commit_ts=commit_ts,
        pin_class="run",
        created_at=_CREATED,
    )


# ============================================================================
# Fakes
# ============================================================================


class _RegistryCursor:
    def __init__(self, registry: _Registry) -> None:
        self._registry = registry
        self._rows: list[tuple[object, ...]] = []

    def execute(self, operation: str, parameters: object = None) -> None:
        self._registry.statements.append((operation, parameters))
        if "pg_advisory_lock" in operation:
            self._registry.locked += 1
        elif "pg_advisory_unlock" in operation:
            self._registry.locked -= 1
        elif operation.startswith("SELECT run_id"):
            self._rows = list(self._registry.rows)
        elif operation.startswith("INSERT INTO lake_pin_registry.pin"):
            assert isinstance(parameters, tuple)
            self._registry.rows.append(tuple(parameters))

    def fetchall(self) -> list[tuple[object, ...]]:
        return list(self._rows)

    def close(self) -> None:
        return None


class _Registry:
    def __init__(self, rows: list[tuple[object, ...]] | None = None) -> None:
        self.statements: list[tuple[str, object]] = []
        self.rows: list[tuple[object, ...]] = list(rows or [])
        self.locked = 0
        self.max_locked = 0

    def cursor(self) -> _RegistryCursor:
        cursor = _RegistryCursor(self)
        return _CursorRecorder(cursor, self)


class _CursorRecorder(_RegistryCursor):
    """A cursor that records the peak lock depth while statements run."""

    def __init__(self, inner: _RegistryCursor, registry: _Registry) -> None:
        super().__init__(registry)
        self._inner = inner

    def execute(self, operation: str, parameters: object = None) -> None:
        self._inner.execute(operation, parameters)
        self._registry.max_locked = max(self._registry.max_locked, self._registry.locked)

    def fetchall(self) -> list[tuple[object, ...]]:
        return self._inner.fetchall()


class _Result:
    def __init__(self, rows: list[tuple[object, ...]] | None = None) -> None:
        self._rows = rows or []

    def fetchall(self) -> list[tuple[object, ...]]:
        return list(self._rows)

    def fetchone(self) -> tuple[object, ...] | None:
        return self._rows[0] if self._rows else None


class _Relation:
    def __init__(self, dataset: str, snapshot_id: int) -> None:
        self.dataset = dataset
        self.snapshot_id = snapshot_id

    def to_arrow_table(self) -> object:
        return ("rows", self.dataset, self.snapshot_id)


class _Lake:
    """A lake double that lists the given snapshots and answers pinned reads."""

    def __init__(self, snapshots: dict[str, list[int]]) -> None:
        self.snapshots = snapshots
        self.statements: list[str] = []
        self.reads: list[tuple[str, int]] = []

    def execute(self, statement: str, parameters: object = None) -> _Result:
        self.statements.append(statement)
        if ".snapshots() ORDER BY snapshot_id" in statement:
            alias = statement.split(".", 1)[0].removeprefix(
                "SELECT snapshot_id, snapshot_time, schema_version, changes FROM "
            )
            rows = [(snapshot_id, _T1, 1, "[]") for snapshot_id in self.snapshots.get(alias, [])]
            return _Result(rows)
        return _Result()

    def sql(self, statement: str) -> _Relation:
        self.statements.append(statement)
        dataset = statement.split("FROM ", 1)[1].split(" AT ", 1)[0].split(".", 1)[1]
        snapshot_id = int(statement.split("AT (VERSION => ")[1].rstrip(")"))
        self.reads.append((dataset, snapshot_id))
        return _Relation(dataset, snapshot_id)


# ============================================================================
# Tests
# ============================================================================


def test_registering_pins_takes_the_shared_lock_and_inserts_one_row_per_catalog() -> None:
    assert REGISTRY_COLUMNS == (
        "run_id",
        "catalog",
        "snapshot_id",
        "commit_ts",
        "pin_class",
        "created_at",
        "released_at",
    )
    assert any("CREATE SCHEMA IF NOT EXISTS lake_pin_registry" in s for s in REGISTRY_DDL)
    assert any("lake_pin_registry.pin" in s for s in REGISTRY_DDL)
    for column in REGISTRY_COLUMNS:
        assert any(column in s for s in REGISTRY_DDL)
    assert PIN_CLASSES == ("run", "reproducibility")

    registry = _Registry()
    register_pins(registry, _manifest(), pin_class="run", created_at=_CREATED)

    operations = [statement for statement, _ in registry.statements]
    lock_at = next(i for i, s in enumerate(operations) if s == "SELECT pg_advisory_lock(%s)")
    inserts = [i for i, s in enumerate(operations) if s.startswith("INSERT INTO")]
    unlock_at = operations.index("SELECT pg_advisory_unlock(%s)")
    assert lock_at < min(inserts)
    assert max(inserts) < unlock_at
    assert all(i < lock_at for i in range(len(operations)) if operations[i].startswith("CREATE"))
    assert registry.max_locked == 1
    assert registry.locked == 0
    params = [p for s, p in registry.statements if s.startswith("INSERT INTO")]
    assert params[0] == ("run-1", "facts", 7, _T1, "run", _CREATED)
    assert params[1] == ("run-1", "research", 3, _T2, "run", _CREATED)
    insert_sql = next(s for s in operations if s.startswith("INSERT INTO"))
    assert "released_at) VALUES (%s, %s, %s, %s, %s, %s, NULL)" in insert_sql


def test_releasing_pins_sets_released_at_once() -> None:
    registry = _Registry()
    released = datetime(2026, 1, 5, 11, 0, tzinfo=UTC)

    release_pins(registry, "run-1", released_at=released)

    operations = [statement for statement, _ in registry.statements]
    assert operations == [
        "SELECT pg_advisory_lock(%s)",
        (
            "UPDATE lake_pin_registry.pin SET released_at = %s"
            " WHERE run_id = %s AND released_at IS NULL"
        ),
        "SELECT pg_advisory_unlock(%s)",
    ]
    assert registry.statements[1][1] == (released, "run-1")
    assert registry.locked == 0

    with pytest.raises(ValueError, match="run_id"):
        release_pins(registry, " ", released_at=released)


def test_register_pins_refuses_an_unknown_pin_class() -> None:
    registry = _Registry()

    with pytest.raises(ValueError, match="pin_class"):
        register_pins(registry, _manifest(), pin_class="forever", created_at=_CREATED)

    assert registry.statements == []


def test_unreleased_pins_reads_the_registry_rows() -> None:
    registry = _Registry([("run-1", "facts", 7, _T1, "run", _CREATED)])

    pins = unreleased_pins(registry)

    assert pins == (_pin("facts", 7, _T1),)
    assert "WHERE released_at IS NULL" in registry.statements[0][0]


def test_a_pinned_read_inside_the_horizon_reads_each_catalog_at_its_snapshot() -> None:
    lake = _Lake({"lake_facts": [7], "lake_research": [3]})
    pins = (_pin("facts", 7, _T1), _pin("research", 3, _T2))
    reads = (
        PinnedRead("facts", "curated.bars", "lake_facts"),
        PinnedRead("research", "research.factors", "lake_research"),
    )

    tables = read_pinned(
        lake,
        reads,
        cut=_cut(),
        pins=pins,
        now=datetime(2026, 1, 5, 11, 0, tzinfo=UTC),
        reproducibility_horizon=timedelta(days=30),
    )

    assert tables == {
        ("facts", "curated.bars"): ("rows", "curated.bars", 7),
        ("research", "research.factors"): ("rows", "research.factors", 3),
    }
    assert lake.reads == [("curated.bars", 7), ("research.factors", 3)]
    assert any("AT (VERSION => 7)" in s for s in lake.statements)
    assert any("AT (VERSION => 3)" in s for s in lake.statements)


def test_a_missing_cross_catalog_pin_fails_closed() -> None:
    lake = _Lake({"lake_facts": [7], "lake_research": [3]})
    pins = (_pin("facts", 7, _T1),)
    reads = (
        PinnedRead("facts", "curated.bars", "lake_facts"),
        PinnedRead("research", "research.factors", "lake_research"),
    )

    with pytest.raises(LakeError, match="no pin for catalog 'research'"):
        read_pinned(
            lake,
            reads,
            cut=_cut(),
            pins=pins,
            now=datetime(2026, 1, 5, 11, 0, tzinfo=UTC),
            reproducibility_horizon=timedelta(days=30),
        )

    assert lake.statements == []
    with pytest.raises(LakeError, match="names snapshot 8, not 3"):
        require_pins(_cut(), (_pin("facts", 7, _T1), _pin("research", 8, _T2)))
    with pytest.raises(LakeError, match="not in the cut"):
        read_pinned(
            lake,
            (PinnedRead("other", "curated.bars", "lake_facts"),),
            cut=_cut(),
            pins=(_pin("facts", 7, _T1), _pin("research", 3, _T2)),
            now=datetime(2026, 1, 5, 11, 0, tzinfo=UTC),
            reproducibility_horizon=timedelta(days=30),
        )


def test_a_pinned_read_past_the_horizon_fails_closed() -> None:
    lake = _Lake({"lake_facts": [7], "lake_research": [3]})
    pins = (_pin("facts", 7, _T1), _pin("research", 3, _T2))
    reads = (
        PinnedRead("facts", "curated.bars", "lake_facts"),
        PinnedRead("research", "research.factors", "lake_research"),
    )
    now = datetime(2026, 2, 5, 0, 0, tzinfo=UTC)

    with pytest.raises(LakeError, match="past the reproducibility horizon"):
        read_pinned(
            lake,
            reads,
            cut=_cut(),
            pins=pins,
            now=now,
            reproducibility_horizon=timedelta(days=30),
        )

    assert lake.reads == []
    with pytest.raises(ValueError, match="non-negative"):
        require_horizon(_cut(), now=now, reproducibility_horizon=timedelta(seconds=-1))


def test_a_pinned_read_of_an_expired_snapshot_fails_closed() -> None:
    lake = _Lake({"lake_facts": [7], "lake_research": []})
    pins = (_pin("facts", 7, _T1), _pin("research", 3, _T2))
    reads = (
        PinnedRead("facts", "curated.bars", "lake_facts"),
        PinnedRead("research", "research.factors", "lake_research"),
    )

    with pytest.raises(LakeError, match="pinned snapshot 3 of catalog 'research'"):
        read_pinned(
            lake,
            reads,
            cut=_cut(),
            pins=pins,
            now=datetime(2026, 1, 5, 11, 0, tzinfo=UTC),
            reproducibility_horizon=timedelta(days=30),
        )

    assert lake.reads == [("curated.bars", 7)]
    with pytest.raises(ValueError, match="at least one read"):
        read_pinned(
            lake,
            (),
            cut=_cut(),
            pins=pins,
            now=datetime(2026, 1, 5, 11, 0, tzinfo=UTC),
            reproducibility_horizon=timedelta(days=30),
        )


def test_lock_helpers_return_and_release_the_shared_key() -> None:
    registry = _Registry()

    assert acquire_lock(registry) == REGISTRY_LOCK_KEY
    release_lock(registry)

    assert [statement for statement, _ in registry.statements] == [
        "SELECT pg_advisory_lock(%s)",
        "SELECT pg_advisory_unlock(%s)",
    ]
    assert registry.statements[0][1] == (REGISTRY_LOCK_KEY,)
