"""Service test of the archive lake against the stack's DolphinDB.

It exports a dataset holding every case two engines could disagree on, reconciles it with DuckDB,
corrupts a published file and sees it quarantined and repaired, and refuses a changed published day
and a day whose order is not a key.
"""

# ============================================================================
# Imports
# ============================================================================

import uuid
from collections.abc import Iterator
from collections.abc import Mapping
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from di_effect_adapters.database.dolphindb.sessions.wrapper import DolphinDbSession
from di_effect_data.io.connectors.database.dolphindb.archive import DolphinDbArchiveSource
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.export import export_archive
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import partition_name
from di_effect_data.io.storage.archive.reconcile import reconcile_archive
from tests._archive import BARS
from tests._archive import hard_rows
from tests._archive import published_file
from tests._archive import reference_digest

# ============================================================================
# Test Data
# ============================================================================

FIRST = date(2026, 1, 2)
SECOND = date(2026, 1, 5)
TODAY = date(2026, 1, 6)
_TEMPORAL = ("dt", "ts", "trade_day")


@pytest.fixture
def warehouse(integration_stack: Mapping[str, str]) -> Iterator[tuple[DolphinDbSession, str]]:
    """Yield a session and a DFS database holding BARS for three days, dropped afterwards."""
    session = DolphinDbSession(
        f"127.0.0.1:{integration_stack['DI_EFFECT_IT_DOLPHINDB_PORT']}",
        user=integration_stack["DI_EFFECT_IT_DOLPHINDB_USER"],
        password=integration_stack["DI_EFFECT_IT_DOLPHINDB_PASSWORD"],
    )
    database = f"dfs://archive_{uuid.uuid4().hex[:12]}"
    session.run_inline(
        f'db = database("{database}", VALUE, 2026.01.01..2026.01.31)\n'
        "schema = table(1:0, `dt`instrument`ts`close`volume`note`trade_day,"
        " [DATE, SYMBOL, TIMESTAMP, DOUBLE, LONG, STRING, DATE])\n"
        "db.createPartitionedTable(schema, `bars, `dt)"
    )
    try:
        for day in (FIRST, SECOND, TODAY):
            _append(session, database, [{"dt": day, **row} for row in hard_rows(day)])
        yield session, database
    finally:
        session.run_inline(f'dropDatabase("{database}")')
        session.session.close()


def _append(session: DolphinDbSession, database: str, rows: list[dict[str, object]]) -> None:
    """Append rows to the warehouse's bars table."""
    frame = pd.DataFrame(rows)
    for column in _TEMPORAL:
        frame[column] = pd.to_datetime(frame[column])
    frame["volume"] = frame["volume"].astype("Int64")
    session.run_inline(f'loadTable("{database}", "bars").append!(data)', data=frame)


def _published_partitions(root: Path) -> list[str]:
    """Return the partition directories the archive root holds."""
    return sorted(path.name for path in (root / BARS.name).glob("dt=*"))


# ============================================================================
# Tests
# ============================================================================


def test_the_archive_contract_holds_against_dolphindb(
    warehouse: tuple[DolphinDbSession, str],
    tmp_path: Path,
) -> None:
    session, database = warehouse
    source = DolphinDbArchiveSource(session, database=database, table="bars")
    manifest = tmp_path / "bars" / MANIFEST

    # The warehouse's own digest equals an independent rendering of the same rows.
    assert source.digest(BARS, FIRST) == reference_digest(BARS, hard_rows(FIRST))

    # Closed days are published and reconcile; today's is left for a later run.
    exported = export_archive(BARS, source, tmp_path, through=SECOND)
    assert exported.published == (FIRST, SECOND)
    assert _published_partitions(tmp_path) == sorted(
        partition_name(BARS, day) for day in (FIRST, SECOND)
    )
    assert reconcile_archive(BARS, tmp_path).clean
    original = manifest.read_bytes()

    # A repeated export changes nothing.
    assert export_archive(BARS, source, tmp_path, through=SECOND, days=[FIRST, SECOND]).unchanged
    assert manifest.read_bytes() == original

    # A corruption is caught, quarantined, and repaired by the next export.
    path = published_file(tmp_path, FIRST)
    data = bytearray(path.read_bytes())
    data[len(data) // 2 : len(data) // 2 + 16] = b"\xff" * 16
    path.write_bytes(bytes(data))
    report = reconcile_archive(BARS, tmp_path)
    assert [finding.day for finding in report.findings] == [FIRST]
    assert export_archive(BARS, source, tmp_path, through=SECOND).published == (FIRST,)
    assert reconcile_archive(BARS, tmp_path).clean
    assert manifest.read_bytes() == original

    # A published day that the warehouse changed is refused.
    _append(session, database, [{"dt": SECOND, **hard_rows(SECOND)[0], "instrument": "601318.SH"}])
    with pytest.raises(ArchiveError, match="the warehouse changed a published partition"):
        export_archive(BARS, source, tmp_path, through=SECOND, days=[SECOND])

    # A day whose order is not a key is refused, and nothing of it is published.
    _append(session, database, [{"dt": TODAY, **hard_rows(TODAY)[0]}])
    with pytest.raises(ArchiveError, match="is not a key"):
        export_archive(BARS, source, tmp_path, through=TODAY)
    assert _published_partitions(tmp_path) == sorted(
        partition_name(BARS, day) for day in (FIRST, SECOND)
    )
    assert manifest.read_bytes() == original
