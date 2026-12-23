"""The daily compare job on a real catalog: block, correct, publish, repeat and revise.

They run only when a catalog and a data directory are named in the environment, as in
`test_research_factor_job.py`.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from collections.abc import Iterator
from collections.abc import Mapping
from datetime import UTC
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

import pytest

# The extra is optional; see `test_ducklake_conflict.py` for why the import is guarded this way.
try:
    import duckdb
except ImportError:  # pragma: no cover - the extra is optional
    duckdb = None

import examples.data_platform.compare.pipeline as pipeline_module
from di_effect_data.cdc.events.normalize import payload_hash
from di_effect_data.contract.claims import build_claim
from di_effect_data.contract.claims import build_correction
from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.ducklake import list_ducklake_snapshots
from di_effect_data.io.storage.lakehouse.claims import append_claims
from di_effect_data.io.storage.lakehouse.claims import read_claims
from di_effect_data.io.storage.lakehouse.verdicts import last_verdicts
from examples.data_platform.compare._projections import build_compare_dagster_projection_bundle
from examples.data_platform.compare.pipeline import DAILY_BARS
from examples.data_platform.compare.pipeline import BlockedDaysError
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
    """The job on tables of its own, with a clock and a contract that the test sets."""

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

    def follow(self, **changes: object) -> None:
        """Change the contract from now on, keeping its id."""
        self.target = CompareTarget(
            contract={**self.target.contract, **changes},
            claims=self.target.claims,
            values=self.target.values,
        )

    def correct(self, *corrections: dict[str, object]) -> None:
        arrival = {"ingested_at": self.now, "known_from": self.now}
        append_claims(
            self.connection, self.target.claims, [{**row, **arrival} for row in corrections]
        )

    def values(self) -> list[tuple[object, ...]]:
        """Return every published value with its verdict id, oldest first."""
        return self.connection.execute(  # type: ignore[attr-defined]
            "SELECT trading_day::VARCHAR, instrument, close, volume, source, verdict_id"
            f" FROM lake.{self.target.values} ORDER BY known_from, trading_day, instrument"
        ).fetchall()

    def closes(self) -> list[tuple[object, ...]]:
        return [(row[0], row[1], str(row[2])) for row in self.values()]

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


def _delivery(
    day: str,
    close: object,
    *,
    right: object = None,
    version: str = "1",
    symbol: str = "AAPL",
    time: str = "00:00:00",
    volume: object = "100",
) -> list[dict[str, object]]:
    """Return one key's claim from each vendor, agreeing on the close unless ``right`` is given."""
    return [
        build_claim(
            {
                "claim_id": f"{source}-{symbol}|{day}-{version}",
                "dataset": "quant.daily_bars",
                "pk": f"{symbol}|{day}",
                "source": source,
                "payload": {"close": given, "volume": volume},
                "valid_from": f"{day}T{time}",
                "ingested_at": "2025-12-31T00:00:00",
            }
        )
        for source, given in ((LEFT, close), (RIGHT, close if right is None else right))
    ]


def _change(claim: Mapping[str, object], content_type: str, payload: object = None) -> dict:
    """Return a correction of one claim; an ``ignore`` revokes it instead."""
    record = {
        **{name: claim[name] for name in ("dataset", "pk", "source")},
        "claim_id": f"{content_type}-{claim['claim_id']}",
        "target": claim["claim_id"],
        "binding": "claim",
        "content_type": content_type,
        "ingested_at": "2025-12-31T00:00:00",
        "submitter": "analyst",
        "approver": "reviewer",
        "reason": "restatement",
        "evidence_ref": "evidence://restatement",
        "before_digest": claim["digest"] or "none",
        "after_digest": payload_hash(payload),
        "idempotency_key": f"{content_type}-{claim['claim_id']}",
    }
    if content_type == "ignore":
        record["revokes"] = claim["claim_id"]
    if payload is not None:
        record["payload"] = payload
    return build_correction(record, published_at="2025-12-31T00:00:00")


# ============================================================================
# Tests
# ============================================================================


def test_the_sample_day_is_blocked_corrected_and_published(job: Job) -> None:
    assert job.land(build_vendor_claims()) == 4
    assert job.compare() == (DayOutcome(FRIDAY, "block", ("difference",), 0),)
    assert job.values() == []

    job.now = "2026-01-05T15:00:00"
    job.correct(build_close_correction())
    assert job.compare() == (DayOutcome(FRIDAY, "pass", (), 2),)

    verdicts = job.verdicts(AAPL, MSFT)
    assert job.values() == [
        (FRIDAY, "AAPL", Decimal("10.0000"), 100, LEFT, verdicts[0]["verdict_id"]),
        (FRIDAY, "MSFT", Decimal("20.0000"), 200, LEFT, verdicts[1]["verdict_id"]),
    ]
    [(known_from,)] = job.connection.execute(  # type: ignore[attr-defined]
        f"SELECT DISTINCT epoch(known_from) FROM lake.{job.target.values}"
    ).fetchall()
    assert datetime.fromtimestamp(known_from, UTC).strftime("%Y-%m-%dT%H:%M:%S") == job.now

    before, job.now = job.snapshots(), "2026-01-06T03:00:00"
    assert job.land(build_vendor_claims()) == 0
    assert job.compare() == (DayOutcome(FRIDAY, "pass", (), 0),)
    assert job.snapshots() == before, "a run in which nothing changed adds no snapshot"


def test_landed_claims_are_known_from_the_landing(job: Job) -> None:
    job.land(_delivery(FRIDAY, "10.00"))

    stored = read_claims(job.connection, job.target.claims, [AAPL])

    assert {(row["ingested_at"], row["known_from"]) for row in stored} == {(job.now, job.now)}


def test_a_later_delivery_appends_a_revision(job: Job) -> None:
    job.land(_delivery(FRIDAY, "10.00"))
    job.compare()
    [first] = job.verdicts(AAPL)

    job.now = "2026-01-06T03:00:00"
    job.land(_delivery(FRIDAY, "10.50", version="2"))
    job.compare()

    [second] = job.verdicts(AAPL)
    assert second["supersedes"] == first["verdict_id"]
    assert [(str(row[2]), row[5]) for row in job.values()] == [
        ("10.0000", first["verdict_id"]),
        ("10.5000", second["verdict_id"]),
    ]


@pytest.mark.parametrize(("winner", "close"), [(LEFT, "10.0000"), (RIGHT, "10.0100")])
def test_the_value_is_the_winners(job: Job, winner: str, close: str) -> None:
    [rule] = CONTRACT["arbitration"]  # type: ignore[misc]
    job.follow(arbitration=[{**rule, "candidates": [winner]}])
    job.land(_delivery(FRIDAY, "10.00", right="10.01"))

    job.compare()

    assert [(str(row[2]), row[4]) for row in job.values()] == [(close, winner)]


def test_another_rule_or_contract_version_publishes_once_more(job: Job) -> None:
    [rule] = CONTRACT["arbitration"]  # type: ignore[misc]
    job.land(_delivery(FRIDAY, "10.00"))
    published = []

    for hour, changes in enumerate(
        ({}, {"arbitration": [{**rule, "rule_version": "arb-2"}]}, {"version": "2.0.0"}), start=10
    ):
        job.follow(**changes)
        for minute in ("00", "30"):
            job.now = f"2026-01-05T{hour}:{minute}:00"
            published += [outcome.published for outcome in job.compare()]

    assert published == [1, 0, 1, 0, 1, 0]


def test_a_key_belongs_to_the_day_it_names(job: Job) -> None:
    left, right = _delivery(FRIDAY, "10.00")
    late = {**right, "valid_from": f"{FRIDAY}T09:30:00"}
    job.land([left, late, *_delivery(MONDAY, "11.00", time="15:00:00")])
    job.correct(
        {
            **_change(left, "overwrite", {"close": "10.00", "volume": "100"}),
            "valid_from": f"{MONDAY}T00:00:00",
        }
    )

    assert [(outcome.day, outcome.published) for outcome in job.compare()] == [
        (FRIDAY, 1),
        (MONDAY, 1),
    ]
    job.now = "2026-01-06T03:00:00"
    assert [outcome.published for outcome in job.compare()] == [0, 0]
    assert job.closes() == [(FRIDAY, "AAPL", "10.0000"), (MONDAY, "AAPL", "11.0000")]


@pytest.mark.parametrize(
    ("given", "reason"),
    [
        ({"close": "10.00005"}, "ValueError: .* would be rounded"),
        ({"close": "10.00", "volume": "100.5"}, "ValueError: .* would be rounded"),
        ({"close": "10.00", "volume": "n/a"}, "InvalidOperation"),
    ],
)
def test_a_day_that_fails_or_is_blocked_does_not_hold_back_another(
    job: Job, given: dict[str, object], reason: str
) -> None:
    bad = _delivery(FRIDAY, **given)  # type: ignore[arg-type]
    differing = _delivery("2026-01-01", "10.00", right="12.00")
    job.land([*bad, *differing, *_delivery(MONDAY, "11.00")])

    blocked, failed, admitted = job.compare()

    assert (blocked.gate, blocked.reasons) == ("block", ("difference",))
    assert failed.gate == "error"
    assert re.match(reason, failed.reasons[0])
    assert (admitted.day, admitted.gate, admitted.published) == (MONDAY, "pass", 1)
    assert job.closes() == [(MONDAY, "AAPL", "11.0000")]
    assert job.verdicts(AAPL) == []


def test_a_value_that_cannot_be_written_leaves_no_verdict(
    job: Job, monkeypatch: pytest.MonkeyPatch
) -> None:
    write = pipeline_module._write_values

    def failing(*arguments: object) -> None:
        write(*arguments)  # type: ignore[arg-type]
        raise OSError("the disk is full")

    monkeypatch.setattr(pipeline_module, "_write_values", failing)
    job.land(_delivery(FRIDAY, "10.00"))

    assert job.compare() == (DayOutcome(FRIDAY, "error", ("OSError: the disk is full",), 0),)
    assert (job.values(), job.verdicts(AAPL)) == ([], [])


def test_a_published_key_that_both_vendors_delete_blocks_its_day(job: Job) -> None:
    aapl, msft = _delivery(FRIDAY, "10.00"), _delivery(FRIDAY, "20.00", symbol="MSFT")
    job.land([*aapl, *msft])
    job.correct(*(_change(claim, "delete") for claim in msft))
    assert [outcome.published for outcome in job.compare()] == [1], "MSFT was never published"

    job.now = "2026-01-06T03:00:00"
    job.correct(*(_change(claim, "delete") for claim in aapl))

    assert job.compare() == (DayOutcome(FRIDAY, "block", (f"withdrawn {AAPL}",), 0),)


def test_a_correction_whose_key_has_no_claim_blocks_its_day(job: Job) -> None:
    job.land(_delivery(FRIDAY, "10.00"))
    mistyped = {**_delivery(FRIDAY, "10.00", symbol="APPL")[0]}
    job.correct({**_change(mistyped, "overwrite", {"close": "9.00", "volume": "100"})})

    assert job.compare() == (DayOutcome(FRIDAY, "block", ("correction_issue",), 0),)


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
    assert job.closes() == [(FRIDAY, "AAPL", "10.5000")]


def test_a_day_that_never_settles_is_reported(job: Job, monkeypatch: pytest.MonkeyPatch) -> None:
    job.land(_delivery(FRIDAY, "10.00"))
    judge, reads = pipeline_module._judge, []

    def overtaken(*arguments: object) -> object:
        judged = judge(*arguments)  # type: ignore[arg-type]
        reads.append(1)
        job.land(_delivery(FRIDAY, f"10.5{len(reads)}", version=f"next-{len(reads)}"))
        return judged

    monkeypatch.setattr(pipeline_module, "_judge", overtaken)

    [outcome] = job.compare()

    assert outcome.gate == "error"
    assert outcome.reasons[0].startswith("StaleCheckError")
    assert (len(reads), job.values()) == (3, [])


def test_dagster_runs_both_steps(job: Job) -> None:
    definitions = build_compare_dagster_projection_bundle().projection("definitions")
    scheduled = definitions.get_job_def("daily_two_source_compare")  # type: ignore[attr-defined]

    with pytest.raises(BlockedDaysError, match=r"2026-01-02 block \(difference\)"):
        scheduled.execute_in_process()
    now = pipeline_module.utc_now()
    correction = {**build_close_correction(), "ingested_at": now, "known_from": now}
    append_claims(job.connection, DAILY_BARS.claims, [correction])

    assert scheduled.execute_in_process().success
    published = job.connection.execute(  # type: ignore[attr-defined]
        f"SELECT count(*) FROM lake.{DAILY_BARS.values}"
    ).fetchall()
    assert published == [(2,)]
