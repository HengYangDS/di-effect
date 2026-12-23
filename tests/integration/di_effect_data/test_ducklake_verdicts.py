"""Acceptance of the verdict log on a real catalog: check, publish, correct, replay and compete.

The claims live in a lake table, each as the JSON text of one claim row. A competing publisher is a
real operating-system process that publishes while this one's transaction is open.

They run only when a catalog and a data directory are named in the environment, as in
`test_ducklake_dataset.py`.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest

# The extra is optional; see `test_ducklake_conflict.py` for why the import is guarded this way.
try:
    import duckdb
except ImportError:  # pragma: no cover - the extra is optional
    duckdb = None

from di_effect_data.contract.claims import build_correction
from di_effect_data.contract.compare import CompareResult
from di_effect_data.contract.compare import compare_sources
from di_effect_data.io.storage.ducklake import DuckLakeCommit
from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.ducklake import list_ducklake_snapshots
from di_effect_data.io.storage.lakehouse import verdicts as verdicts_module
from di_effect_data.io.storage.lakehouse.checked_write import StaleCheckError
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.verdicts import ensure_verdict_log
from di_effect_data.io.storage.lakehouse.verdicts import last_verdicts
from di_effect_data.io.storage.lakehouse.verdicts import publish_verdicts
from tests.integration.di_effect_data.test_ducklake_checked_write import _await
from tests.unit.di_effect_data.contract.test_compare import K1
from tests.unit.di_effect_data.contract.test_compare import K2
from tests.unit.di_effect_data.contract.test_compare import LEFT
from tests.unit.di_effect_data.contract.test_compare import LEFT_AAPL
from tests.unit.di_effect_data.contract.test_compare import RIGHT
from tests.unit.di_effect_data.contract.test_compare import _claim
from tests.unit.di_effect_data.contract.test_compare import _contract
from tests.unit.di_effect_data.contract.test_compare import _correction
from tests.unit.di_effect_data.contract.test_compare import _pair
from tests.unit.di_effect_data.contract.test_compare_rules import AAPL
from tests.unit.di_effect_data.contract.test_compare_rules import FIRST
from tests.unit.di_effect_data.contract.test_compare_rules import RELEASE
from tests.unit.di_effect_data.contract.test_compare_rules import SECOND

# ============================================================================
# Test Data
# ============================================================================

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(duckdb is None, reason="install the duckdb extra to run"),
    pytest.mark.skipif(
        not (
            os.environ.get("DI_EFFECT_DUCKLAKE_CATALOG")
            and os.environ.get("DI_EFFECT_DUCKLAKE_DATA")
        ),
        reason="set DI_EFFECT_DUCKLAKE_CATALOG and DI_EFFECT_DUCKLAKE_DATA to run",
    ),
]

AGREED = [
    _claim("left-AAPL", LEFT, AAPL, LEFT_AAPL),
    _claim("right-AAPL", RIGHT, AAPL, LEFT_AAPL),
]

_COMPETITOR = """
import sys, time
from pathlib import Path
from tests.integration.di_effect_data.test_ducklake_verdicts import Day

mark, as_of, gate = sys.argv[1], sys.argv[2], Path(sys.argv[3])
day = Day(mark)
(gate / "ready").touch()
deadline = time.monotonic() + 60
while not (gate / "compared").exists():
    if time.monotonic() > deadline:
        sys.exit("TIMED-OUT waiting for the open publication")
    time.sleep(0.02)
assert day.publish(*day.judge(as_of)).value == 1
(gate / "committed").touch()
"""

# ============================================================================
# Fixtures
# ============================================================================


class Day:
    """One dataset's claims table and its part of the verdict log, on a connection of its own."""

    def __init__(self, mark: str) -> None:
        self.mark, self.dataset, self.claims = mark, f"quant.{mark}", f"curated.claims_{mark}"
        self.connection = connect_ducklake(
            catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
            data_path=os.environ["DI_EFFECT_DUCKLAKE_DATA"],
        )

    def run(self, statement: str, parameters: tuple[object, ...] = ()) -> list[tuple[object, ...]]:
        return self.connection.execute(statement, list(parameters)).fetchall()  # type: ignore[attr-defined]

    def create(self) -> None:
        self.run("CREATE SCHEMA IF NOT EXISTS lake.curated")
        self.run(f"CREATE TABLE lake.{self.claims} (body VARCHAR)")
        ensure_verdict_log(self.connection)

    def add(self, *claims: dict[str, object]) -> None:
        for claim in claims:
            self.run(f"INSERT INTO lake.{self.claims} VALUES (?)", (json.dumps(claim),))

    def snapshot(self) -> int:
        return list_ducklake_snapshots(self.connection)[-1].snapshot_id

    def judge(self, as_of: str, **options: object) -> tuple[CompareResult, int]:
        """Read the claims and the last verdicts at one snapshot and compare them."""
        snapshot = self.snapshot()
        bodies = self.run(f"SELECT body FROM lake.{self.claims} AT (VERSION => {snapshot})")
        claims = [json.loads(str(body)) for (body,) in bodies]
        contract = {**_contract(), "id": self.dataset, "arbitration": options.pop("rules", [FIRST])}
        previous = self.last(as_of, [claim["pk"] for claim in claims], snapshot=snapshot)
        result = compare_sources(
            contract,
            claims,
            left=LEFT,
            right=RIGHT,
            as_of=as_of,
            previous_verdicts=previous,
            **options,  # type: ignore[arg-type]
        )
        return result, snapshot

    def publish(self, result: CompareResult, snapshot: int) -> DuckLakeCommit[int]:
        return publish_verdicts(self.connection, result, tables=[self.claims], snapshot=snapshot)

    def last(
        self, as_of: str, pks: list[str] | None = None, snapshot: int | None = None
    ) -> list[dict[str, object]]:
        return last_verdicts(
            self.connection, self.dataset, pks or [AAPL], as_of=as_of, snapshot=snapshot
        )

    def stored(self) -> tuple[int, int]:
        """Return how many verdict rows and evidence rows the log holds for the dataset."""
        [(verdicts,)] = self.run(
            "SELECT count(*) FROM lake.lake_verdicts WHERE dataset = ?", (self.dataset,)
        )
        [(evidence,)] = self.run(
            "SELECT count(*) FROM lake.lake_compare_evidence WHERE dataset = ?", (self.dataset,)
        )
        return int(str(verdicts)), int(str(evidence))


@pytest.fixture
def day() -> Iterator[Day]:
    opened = Day(uuid4().hex[:10])
    opened.create()
    try:
        yield opened
    finally:
        opened.connection.close()  # type: ignore[attr-defined]


# ============================================================================
# Private Helpers
# ============================================================================


def _publish_overtaken(
    day: Day,
    as_of: str,
    gate: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    other: str,
    other_as_of: str,
) -> DuckLakeCommit[int]:
    """Publish at ``as_of`` while another process publishes ``other`` inside the first attempt."""
    process = subprocess.Popen(
        [sys.executable, "-c", _COMPETITOR, other, other_as_of, str(gate)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    insert = verdicts_module.append_records

    def pausing(*arguments: object) -> None:
        # The log has been compared by now; the other process commits before this one does.
        (gate / "compared").touch()
        _await(gate / "committed", process)
        insert(*arguments)  # type: ignore[arg-type]

    try:
        _await(gate / "ready", process)
        judged = day.judge(as_of)
        monkeypatch.setattr(verdicts_module, "append_records", pausing)
        return day.publish(*judged)
    finally:
        process.kill()
        process.communicate()


# ============================================================================
# Tests
# ============================================================================


def test_a_blocked_day_is_corrected_published_and_read_at_both_cutoffs(day: Day) -> None:
    day.add(*_pair())
    blocked, snapshot = day.judge(K1)
    assert blocked.reasons == ("difference",)
    with pytest.raises(LakeError, match="publishes no verdict"):
        day.publish(blocked, snapshot)

    day.add(build_correction(_correction(), published_at=K2))
    corrected, snapshot = day.judge(K2)
    commit = day.publish(corrected, snapshot)

    assert (commit.value, commit.attempts) == (2, 1)
    keys = [str(row["pk"]) for row in corrected.verdicts]
    assert day.last(K2, keys) == list(corrected.verdicts)
    assert day.last(K1, keys) == []
    assert day.run(
        "SELECT reference FROM lake.lake_compare_evidence WHERE dataset = ?", (day.dataset,)
    ) == [(corrected.verdicts[0]["evidence_ref"],)]


def test_a_rule_change_needs_a_release_to_be_published(day: Day) -> None:
    day.add(*AGREED)
    day.publish(*day.judge(K1))
    [first] = day.last(K1)

    blocked, _snapshot = day.judge(K2, rules=[FIRST, SECOND])
    released, snapshot = day.judge(K2, rules=[FIRST, SECOND], release=RELEASE)
    day.publish(released, snapshot)

    assert blocked.reasons == ("flip",)
    [second] = day.last(K2)
    assert (first["winner"], second["winner"]) == (LEFT, RIGHT)
    assert second["supersedes"] == first["verdict_id"]
    assert day.last(K1) == [first]


def test_publishing_again_writes_nothing(day: Day) -> None:
    day.add(*AGREED)
    day.publish(*day.judge(K1))
    before = day.snapshot()

    assert day.publish(*day.judge(K1)).value == 0
    ensure_verdict_log(day.connection)

    assert day.stored() == (1, 1)
    assert day.snapshot() == before, "neither call may leave a snapshot"


def test_a_pinned_read_does_not_see_a_verdict_published_later(day: Day) -> None:
    day.add(*AGREED)
    before = day.snapshot()
    day.publish(*day.judge(K1))

    assert day.last(K1, snapshot=before) == []
    assert len(day.last(K1)) == 1


def test_changed_claims_refuse_the_publication(day: Day) -> None:
    day.add(*AGREED)
    judged = day.judge(K1)
    day.add(_claim("left-late", LEFT, "MSFT|2026-01-02", LEFT_AAPL))

    with pytest.raises(StaleCheckError, match=f"{day.claims} changed"):
        day.publish(*judged)

    assert day.stored() == (0, 0)


def test_a_second_publisher_of_the_key_refuses_the_first(
    day: Day, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    day.add(*AGREED)

    with pytest.raises(StaleCheckError, match="the last published one is"):
        _publish_overtaken(day, K2, tmp_path, monkeypatch, other=day.mark, other_as_of=K1)

    assert day.stored() == (1, 1)
    assert [row["known_from"] for row in day.last(K2)] == [K1]


def test_two_publishers_of_one_compare_leave_it_once(
    day: Day, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    day.add(*AGREED)

    commit = _publish_overtaken(day, K1, tmp_path, monkeypatch, other=day.mark, other_as_of=K1)

    assert (commit.value, commit.attempts) == (0, 2)
    assert day.stored() == (1, 1)


def test_another_datasets_publication_costs_one_attempt(
    day: Day, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = Day(uuid4().hex[:10])
    other.create()
    other.add(*AGREED)
    day.add(*AGREED)

    commit = _publish_overtaken(day, K1, tmp_path, monkeypatch, other=other.mark, other_as_of=K1)

    assert (commit.value, commit.attempts) == (1, 2)
    assert (day.stored(), other.stored()) == ((1, 1), (1, 1))
    other.connection.close()  # type: ignore[attr-defined]
