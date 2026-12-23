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
from datetime import date
from datetime import datetime
from decimal import Decimal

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
from di_effect_data.io.storage.lakehouse.claims import claim_keys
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
_CLOSE = Decimal("0.0001")
_JUDGED = ("winner", "rule_version", "contract_version", "input_digest")


class BlockedDaysError(RuntimeError):
    """The compare did not admit every day; the admitted ones are published."""


@frozen
class CompareTarget:
    """What the job compares and where it keeps it.

    Attributes:
        contract: The dataset contract; its id names the dataset in the verdict log.
        claims: The ``raw.table`` of the vendors' claims; a key is ``instrument|trading day``.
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
        day: The trading day, as the claims' keys name it.
        gate: The compare's gate, or ``error`` when the day could not be judged or published.
        reasons: Why the day was not admitted; empty when it was.
        published: The values published; zero for a day that is unchanged or not admitted.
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

    One day's failure is that day's outcome and does not hold back the others.
    """
    connection = _open(settings, target)
    try:
        days: dict[str, list[str]] = {}
        for pk in claim_keys(connection, target.claims):
            days.setdefault(pk.rpartition("|")[2], []).append(pk)
        # shortcut: every run compares every day, so that a rule change reaches the old ones; select
        # the days with new claims or another rule once the table holds years of them.
        return tuple(
            _outcome(connection, day, pks, target, clock) for day, pks in sorted(days.items())
        )
    finally:
        connection.close()


def require_admitted(outcomes: Sequence[DayOutcome]) -> None:
    """Fail naming each day that was not admitted, for the orchestrator to show."""
    if not outcomes:
        raise BlockedDaysError("the claims table holds no day to compare")
    blocked = [
        f"{outcome.day} {outcome.gate} ({', '.join(outcome.reasons)})"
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
    def _publish_daily_bars(_landed: object = None) -> None:
        # Dagster hands each step the outputs of the steps that it depends on.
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


def _outcome(
    lake: DynamicValue, day: str, pks: list[str], target: CompareTarget, clock: Callable[[], str]
) -> DayOutcome:
    """Compare and publish one day, turning whatever stops it into its outcome."""
    try:
        return _compare_day(lake, day, pks, target, clock)
    except Exception as exc:  # noqa: BLE001 - one day must not hold back the others
        return DayOutcome(day, "error", (f"{type(exc).__name__}: {exc}",), 0)


def _compare_day(
    lake: DynamicValue, day: str, pks: list[str], target: CompareTarget, clock: Callable[[], str]
) -> DayOutcome:
    """Compare one day and publish it when it is admitted and differs from what is published."""
    trading_day = date.fromisoformat(day)
    for read in range(1, _READS + 1):
        snapshot = list_ducklake_snapshots(lake)[-1].snapshot_id
        claims = read_claims(lake, target.claims, pks, snapshot=snapshot)
        result, previous = _judge(lake, claims, pks, target.contract, clock(), snapshot)
        withdrawn = {row["pk"] for row in previous} - {row["pk"] for row in result.verdicts}
        if result.gate != "pass":
            return DayOutcome(day, result.gate, result.reasons, 0)
        if withdrawn:
            # Both vendors deleted a published key: it has no verdict that could replace the last.
            return DayOutcome(day, "block", tuple(f"withdrawn {pk}" for pk in sorted(withdrawn)), 0)
        if not _changed(result.verdicts, previous):
            return DayOutcome(day, result.gate, (), 0)
        values = _values(trading_day, result, claims)
        try:
            commit = publish_verdicts(
                lake,
                result,
                tables=[target.claims],
                snapshot=snapshot,
                write=lambda _lake, values=values: _write_values(lake, target.values, values),
            )
        except StaleCheckError:
            if read == _READS:
                raise
            continue
        return DayOutcome(day, result.gate, (), commit.value)
    raise AssertionError("the last read returns or raises")


def _judge(
    lake: DynamicValue,
    claims: list[Row],
    pks: list[str],
    contract: Mapping[str, object],
    as_of: str,
    snapshot: int,
) -> tuple[CompareResult, list[Row]]:
    """Compare a day's claims against its last verdicts, both read at one snapshot."""
    previous = last_verdicts(lake, str(contract["id"]), pks, as_of=as_of, snapshot=snapshot)
    result = compare_sources(
        contract, claims, left=LEFT, right=RIGHT, as_of=as_of, previous_verdicts=previous
    )
    return result, previous


def _changed(verdicts: Sequence[Row], previous: Sequence[Row]) -> bool:
    """Whether any verdict says something its key's last published one did not."""
    published = {row["pk"]: [row[name] for name in _JUDGED] for row in previous}
    return any(published.get(row["pk"]) != [row[name] for name in _JUDGED] for row in verdicts)


def _values(day: date, result: CompareResult, claims: list[Row]) -> list[object]:
    """Return the columns of each verdict's value: the winner's corrected row, stored exactly.

    Raises:
        ValueError: A close or a volume would be rounded to fit its column.
    """
    as_of, winner = str(result.verdicts[0]["known_from"]), str(result.verdicts[0]["winner"])
    view = corrected_source_view(claims, source=winner, as_of=as_of)
    rows = {row["pk"]: row for row in view.rows}
    closes: list[Decimal] = []
    volumes: list[int] = []
    for verdict in result.verdicts:
        bar = json.loads(str(rows[verdict["pk"]]["payload"]))
        close, volume = Decimal(str(bar["close"])), Decimal(str(bar["volume"]))
        if close != close.quantize(_CLOSE) or volume != volume.to_integral_value():
            raise ValueError(f"{verdict['pk']}: {bar} would be rounded")
        closes.append(close)
        volumes.append(int(volume))
    return [
        day,
        [str(row["pk"]).rpartition("|")[0] for row in result.verdicts],
        closes,
        volumes,
        winner,
        parse_ts(as_of),
        [row["verdict_id"] for row in result.verdicts],
    ]


def _write_values(lake: DynamicValue, table: str, values: list[object]) -> None:
    """Append the values, one list for each column that differs between them."""
    lake.execute(
        f"INSERT INTO lake.{table} SELECT ?::DATE, unnest(?::VARCHAR[]),"
        " unnest(?::DECIMAL(18, 4)[]), unnest(?::BIGINT[]), ?, ?::TIMESTAMP WITH TIME ZONE,"
        " unnest(?::VARCHAR[])",
        values,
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
