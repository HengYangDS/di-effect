"""Daily two-source compare spec source.

Responsibility:
    Land two vendors' daily bars as claims, compare every day they hold, publish the admitted values
    with their verdicts, and build the daily pipeline that runs both steps.
Usage:
    Import the spec builder from the projection helpers; Dagster runs the steps through the
    examples' code location. The settings are read when a step runs, never at import.
Boundary:
    The job and its two tables only. The vendors are the quant example's sample day; the compare
    stays in ``di_effect_data.contract``, the claims table, the lock and the verdict log in
    ``di_effect_data.io.storage.lakehouse``.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from datetime import timedelta

from attrs import frozen

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.cdc.events.normalize import Row
from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.contract.claims import corrected_source_view
from di_effect_data.contract.compare import CompareResult
from di_effect_data.contract.compare import compare_sources
from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.ducklake import list_ducklake_snapshots
from di_effect_data.io.storage.lakehouse.checked_write import StaleCheckError
from di_effect_data.io.storage.lakehouse.claims import append_claims
from di_effect_data.io.storage.lakehouse.claims import ensure_claims_table
from di_effect_data.io.storage.lakehouse.claims import read_claims
from di_effect_data.io.storage.lakehouse.verdicts import ensure_verdict_log
from di_effect_data.io.storage.lakehouse.verdicts import last_verdicts
from di_effect_data.io.storage.lakehouse.verdicts import publish_verdicts
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import PipelineSpec

# isort: split
from examples.data_platform.quant._daily_two_source.constants import CONTRACT
from examples.data_platform.quant._daily_two_source.constants import LEFT
from examples.data_platform.quant._daily_two_source.constants import RIGHT
from examples.data_platform.quant._daily_two_source.steps import build_vendor_claims
from examples.data_platform.research.pipeline import ResearchSettings

# ============================================================================
# Types and Constants
# ============================================================================

CLAIMS_DATASET_ID = "ds://raw/daily_bar_claims"
VALUES_DATASET_ID = "ds://curated/daily_bars"
# Cron in UTC, after the lake export at 00:30 and the factors at 02:00.
COMPARE_SCHEDULE = "0 3 * * *"

_TEXT = "%Y-%m-%dT%H:%M:%S"
# How often one day is read and compared again when its claims change before it is published.
_READS = 3
_JUDGED = ("winner", "rule_version", "contract_version", "input_digest")


class BlockedDaysError(RuntimeError):
    """The compare did not admit every day; the admitted ones are published."""


@frozen
class CompareTarget:
    """What the job compares and where it keeps it.

    Attributes:
        contract: The dataset contract; its id names the dataset in the verdict log.
        claims: The ``namespace.table`` of the vendors' claims.
        values: The ``namespace.table`` of the published values.
    """

    contract: Mapping[str, object]
    claims: str
    values: str


DAILY_BARS = CompareTarget(
    contract=CONTRACT, claims="raw.daily_bar_claims", values="curated.daily_bars"
)


@frozen
class DayOutcome:
    """What one day's compare came to.

    Attributes:
        day: The start of the day's valid time.
        gate: The compare's gate.
        reasons: Why the gate did not pass; empty when it did.
        published: The values published; zero for a blocked or an unchanged day.
    """

    day: str
    gate: str
    reasons: tuple[str, ...]
    published: int


# ============================================================================
# Public API
# ============================================================================


def utc_now() -> str:
    """Return the present as a knowledge time."""
    return datetime.now(UTC).strftime(_TEXT)


def land_vendor_claims(
    settings: ResearchSettings,
    claims: Sequence[Row],
    *,
    target: CompareTarget = DAILY_BARS,
    clock: Callable[[], str] = utc_now,
) -> int:
    """Append the claims that are not stored yet, known from now, and return how many."""
    connection = _open(settings, target)
    try:
        now = clock()
        arrived = [{**claim, "ingested_at": now, "known_from": now} for claim in claims]
        return append_claims(connection, target.claims, arrived).value
    finally:
        connection.close()


def run_daily_compare(
    settings: ResearchSettings,
    *,
    target: CompareTarget = DAILY_BARS,
    clock: Callable[[], str] = utc_now,
) -> tuple[DayOutcome, ...]:
    """Compare every day the claims hold and publish each admitted day that changed.

    Raises:
        StaleCheckError: A day's claims changed on each of its reads.
    """
    connection = _open(settings, target)
    try:
        # shortcut: every run compares every day, so that a rule change reaches the old ones; select
        # the days with new claims or another rule once the table holds years of them.
        return tuple(
            _compare_day(connection, day, target, clock) for day in _days(connection, target)
        )
    finally:
        connection.close()


def require_admitted(outcomes: Sequence[DayOutcome]) -> None:
    """Fail naming each day whose gate did not pass, for the orchestrator to show."""
    blocked = [
        f"{outcome.day[:10]} {outcome.gate} ({', '.join(outcome.reasons)})"
        for outcome in outcomes
        if outcome.gate != "pass"
    ]
    if blocked:
        raise BlockedDaysError("; ".join(blocked))


def build_daily_compare_spec() -> PipelineSpec:
    """Build the daily pipeline that lands the vendors' claims and publishes the admitted days."""

    @step(name="land_vendor_claims", outputs=(CLAIMS_DATASET_ID,))
    def _land_vendor_claims() -> None:
        land_vendor_claims(ResearchSettings.from_environ(), build_vendor_claims())

    @step(name="publish_daily_bars", inputs=(CLAIMS_DATASET_ID,), outputs=(VALUES_DATASET_ID,))
    def _publish_daily_bars() -> None:
        require_admitted(run_daily_compare(ResearchSettings.from_environ()))

    return (
        pipeline("daily_two_source_compare", metadata=_catalog_metadata())
        .schedule(COMPARE_SCHEDULE)
        .steps(_land_vendor_claims, _publish_daily_bars)
        .build()
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _open(settings: ResearchSettings, target: CompareTarget) -> DynamicValue:
    """Connect and create the job's tables when absent, before any compare takes its snapshot."""
    connection: DynamicValue = connect_ducklake(
        catalog=settings.catalog, data_path=settings.data_path
    )
    ensure_claims_table(connection, target.claims)
    ensure_verdict_log(connection)
    connection.execute(f"CREATE SCHEMA IF NOT EXISTS lake.{target.values.split('.')[0]}")
    connection.execute(
        f"CREATE TABLE IF NOT EXISTS lake.{target.values} (trading_day DATE, instrument VARCHAR,"
        " close DECIMAL(18, 4), volume BIGINT, source VARCHAR,"
        " known_from TIMESTAMP WITH TIME ZONE, verdict_id VARCHAR)"
    )
    return connection


def _days(lake: DynamicValue, target: CompareTarget) -> list[datetime]:
    """Return the start of each day the claims hold, oldest first."""
    rows = lake.execute(
        f"SELECT DISTINCT epoch(valid_from) FROM lake.{target.claims}"
        " WHERE valid_from IS NOT NULL ORDER BY 1"
    ).fetchall()
    return [datetime.fromtimestamp(seconds, UTC) for (seconds,) in rows]


def _compare_day(
    lake: DynamicValue, day: datetime, target: CompareTarget, clock: Callable[[], str]
) -> DayOutcome:
    """Compare one day and publish it when it is admitted and differs from what is published."""
    start, end = day.strftime(_TEXT), (day + timedelta(days=1)).strftime(_TEXT)
    for read in range(1, _READS + 1):
        snapshot = list_ducklake_snapshots(lake)[-1].snapshot_id
        claims = read_claims(lake, target.claims, valid_from=start, valid_to=end, snapshot=snapshot)
        result, previous = _judge(lake, claims, target.contract, clock(), snapshot)
        if result.gate != "pass" or not _changed(result.verdicts, previous):
            return DayOutcome(start, result.gate, result.reasons, 0)
        try:
            commit = publish_verdicts(
                lake,
                result,
                tables=[target.claims],
                snapshot=snapshot,
                write=lambda _lake, result=result, claims=claims: _write_values(
                    lake, target.values, day, result, claims
                ),
            )
        except StaleCheckError:
            if read == _READS:
                raise
            continue
        return DayOutcome(start, result.gate, (), commit.value)
    raise AssertionError("the last read returns or raises")


def _judge(
    lake: DynamicValue,
    claims: list[Row],
    contract: Mapping[str, object],
    as_of: str,
    snapshot: int,
) -> tuple[CompareResult, list[Row]]:
    """Compare a day's claims against its last verdicts, both read at one snapshot."""
    pks = {str(claim["pk"]) for claim in claims}
    previous = last_verdicts(lake, str(contract["id"]), pks, as_of=as_of, snapshot=snapshot)
    result = compare_sources(
        contract, claims, left=LEFT, right=RIGHT, as_of=as_of, previous_verdicts=previous
    )
    return result, previous


def _changed(verdicts: Sequence[Row], previous: Sequence[Row]) -> bool:
    """Whether any verdict says something its key's last published one did not."""
    published = {row["pk"]: [row[name] for name in _JUDGED] for row in previous}
    return any(published.get(row["pk"]) != [row[name] for name in _JUDGED] for row in verdicts)


def _write_values(
    lake: DynamicValue, table: str, day: datetime, result: CompareResult, claims: list[Row]
) -> None:
    """Append each verdict's value: the winner's corrected row, under the verdict's id."""
    as_of, winner = str(result.verdicts[0]["known_from"]), str(result.verdicts[0]["winner"])
    view = corrected_source_view(claims, source=winner, as_of=as_of)
    bars = {row["pk"]: json.loads(str(row["payload"])) for row in view.rows if not row["masked"]}
    pks = [str(row["pk"]) for row in result.verdicts]
    lake.execute(
        f"INSERT INTO lake.{table} SELECT ?::DATE, unnest(?::VARCHAR[]),"
        " unnest(?::DECIMAL(18, 4)[]), unnest(?::BIGINT[]), ?, ?::TIMESTAMP WITH TIME ZONE,"
        " unnest(?::VARCHAR[])",
        [
            day.date(),
            [pk.split("|")[0] for pk in pks],
            [bars[pk]["close"] for pk in pks],
            [bars[pk]["volume"] for pk in pks],
            winner,
            parse_ts(as_of),
            [row["verdict_id"] for row in result.verdicts],
        ],
    )


def _catalog_metadata() -> dict[str, object]:
    """Return the catalog metadata of the pipeline.

    The steps read and write through the lakehouse package themselves, so they declare no connector
    metadata for the kit to run.
    """
    return {
        "catalog.name": "daily_two_source_compare",
        "catalog.owner": "data-platform",
        "dataset.id": VALUES_DATASET_ID,
        "ownership.team": "data-platform",
        "release.version": "2026.12",
    }
