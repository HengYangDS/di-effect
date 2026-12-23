"""The daily compare job on a real catalog: block, correct, publish, repeat and revise.

They run only when a catalog and a data directory are named in the environment, as in
`test_research_factor_job.py`.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Iterator
from decimal import Decimal
from uuid import uuid4

import pytest

# The extra is optional; see `test_ducklake_conflict.py` for why the import is guarded this way.
try:
    import duckdb
except ImportError:  # pragma: no cover - the extra is optional
    duckdb = None

import examples.data_platform.compare.pipeline as pipeline_module
from di_effect_data.contract.claims import build_claim
from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.ducklake import list_ducklake_snapshots
from di_effect_data.io.storage.lakehouse.checked_write import StaleCheckError
from di_effect_data.io.storage.lakehouse.claims import append_claims
from di_effect_data.io.storage.lakehouse.verdicts import last_verdicts
from examples.data_platform.compare.pipeline import CompareTarget
from examples.data_platform.compare.pipeline import DayOutcome
from examples.data_platform.compare.pipeline import land_vendor_claims
from examples.data_platform.compare.pipeline import run_daily_compare
from examples.data_platform.quant._daily_two_source.constants import CONTRACT
from examples.data_platform.quant._daily_two_source.constants import LEFT
from examples.data_platform.quant._daily_two_source.constants import RIGHT
from examples.data_platform.quant._daily_two_source.steps import build_close_correction
from examples.data_platform.quant._daily_two_source.steps import build_vendor_claims
from examples.data_platform.research.pipeline import ResearchSettings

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

FRIDAY, MONDAY = "2026-01-02", "2026-01-05"
AAPL, MSFT = f"AAPL|{FRIDAY}", f"MSFT|{FRIDAY}"

# ============================================================================
# Fixtures
# ============================================================================


class Job:
    """The job on tables of its own, with a clock that the test sets."""

    def __init__(self) -> None:
        self.settings = ResearchSettings.from_environ()
        mark = uuid4().hex[:10]
        self.target = CompareTarget(
            contract={**CONTRACT, "id": f"quant.{mark}"},
            claims=f"raw.claims_{mark}",
            values=f"curated.bars_{mark}",
        )
        self.now = "2026-01-05T09:00:00"
        self.connection = connect_ducklake(
            catalog=self.settings.catalog, data_path=self.settings.data_path
        )

    def land(self, claims: list[dict[str, object]]) -> int:
        return land_vendor_claims(self.settings, claims, target=self.target, clock=lambda: self.now)

    def compare(self) -> tuple[DayOutcome, ...]:
        return run_daily_compare(self.settings, target=self.target, clock=lambda: self.now)

    def correct(self) -> None:
        arrival = {"ingested_at": self.now, "known_from": self.now}
        append_claims(
            self.connection, self.target.claims, [{**build_close_correction(), **arrival}]
        )

    def values(self) -> list[tuple[object, ...]]:
        """Return every published value with its verdict id, oldest first."""
        return self.connection.execute(  # type: ignore[attr-defined]
            "SELECT trading_day::VARCHAR, instrument, close, volume, source, verdict_id"
            f" FROM lake.{self.target.values} ORDER BY known_from, instrument"
        ).fetchall()

    def verdicts(self, *pks: str) -> list[dict[str, object]]:
        return last_verdicts(
            self.connection, str(self.target.contract["id"]), pks, as_of="2026-12-01T00:00:00"
        )

    def snapshots(self) -> int:
        return len(list_ducklake_snapshots(self.connection))


@pytest.fixture
def job() -> Iterator[Job]:
    opened = Job()
    try:
        yield opened
    finally:
        opened.connection.close()  # type: ignore[attr-defined]


# ============================================================================
# Private Helpers
# ============================================================================


def _delivery(day: str, close: str, *, version: str = "1") -> list[dict[str, object]]:
    """Return one key's claim from each vendor, agreeing on the close."""
    return [
        build_claim(
            {
                "claim_id": f"{source}-AAPL|{day}-{version}",
                "dataset": "quant.daily_bars",
                "pk": f"AAPL|{day}",
                "source": source,
                "payload": {"close": close, "volume": "100"},
                "valid_from": f"{day}T00:00:00",
                "ingested_at": "2026-01-05T09:00:00",
            }
        )
        for source in (LEFT, RIGHT)
    ]


# ============================================================================
# Tests
# ============================================================================


def test_the_sample_day_is_blocked_corrected_and_published(job: Job) -> None:
    assert job.land(build_vendor_claims()) == 4
    blocked = job.compare()
    assert blocked == (DayOutcome(f"{FRIDAY}T00:00:00", "block", ("difference",), 0),)
    assert job.values() == []

    job.now = "2026-01-05T15:00:00"
    job.correct()
    assert job.compare() == (DayOutcome(f"{FRIDAY}T00:00:00", "pass", (), 2),)

    ids = [row["verdict_id"] for row in job.verdicts(AAPL, MSFT)]
    assert job.values() == [
        (FRIDAY, "AAPL", Decimal("10.0000"), 100, LEFT, ids[0]),
        (FRIDAY, "MSFT", Decimal("20.0000"), 200, LEFT, ids[1]),
    ]

    before, job.now = job.snapshots(), "2026-01-06T03:00:00"
    assert job.land(build_vendor_claims()) == 0
    assert job.compare() == (DayOutcome(f"{FRIDAY}T00:00:00", "pass", (), 0),)
    assert job.snapshots() == before, "a run in which nothing changed adds no snapshot"


def test_a_later_delivery_appends_a_revision(job: Job) -> None:
    job.land(_delivery(FRIDAY, "10.00"))
    job.compare()
    [first] = job.verdicts(AAPL)

    job.now = "2026-01-06T03:00:00"
    job.land(_delivery(FRIDAY, "10.50", version="2"))
    job.compare()

    [second] = job.verdicts(AAPL)
    assert second["supersedes"] == first["verdict_id"]
    assert [(row[2], row[5]) for row in job.values()] == [
        (Decimal("10.0000"), first["verdict_id"]),
        (Decimal("10.5000"), second["verdict_id"]),
    ]


def test_a_blocked_day_does_not_hold_back_another(job: Job) -> None:
    job.land([*build_vendor_claims(), *_delivery(MONDAY, "11.00")])

    friday, monday = job.compare()

    assert (friday.gate, friday.published) == ("block", 0)
    assert (monday.day, monday.gate, monday.published) == (f"{MONDAY}T00:00:00", "pass", 1)
    assert [row[:3] for row in job.values()] == [(MONDAY, "AAPL", Decimal("11.0000"))]


def test_a_day_whose_claims_change_is_read_again(job: Job, monkeypatch: pytest.MonkeyPatch) -> None:
    job.land(_delivery(FRIDAY, "10.00"))
    judge, reads = pipeline_module._judge, []

    def overtaken(*arguments: object) -> object:
        judged = judge(*arguments)  # type: ignore[arg-type]
        reads.append(1)
        if len(reads) == 1:
            job.land(_delivery(FRIDAY, "10.50", version="2"))
        return judged

    monkeypatch.setattr(pipeline_module, "_judge", overtaken)

    assert [outcome.published for outcome in job.compare()] == [1]
    assert len(reads) == 2
    assert [row[2] for row in job.values()] == [Decimal("10.5000")]


def test_a_day_that_never_settles_fails(job: Job, monkeypatch: pytest.MonkeyPatch) -> None:
    job.land(_delivery(FRIDAY, "10.00"))
    judge, reads = pipeline_module._judge, []

    def overtaken(*arguments: object) -> object:
        judged = judge(*arguments)  # type: ignore[arg-type]
        reads.append(1)
        job.land(_delivery(FRIDAY, f"10.5{len(reads)}", version=f"next-{len(reads)}"))
        return judged

    monkeypatch.setattr(pipeline_module, "_judge", overtaken)

    with pytest.raises(StaleCheckError):
        job.compare()

    assert (len(reads), job.values()) == (3, [])
