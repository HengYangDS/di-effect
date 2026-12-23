"""Tests for what the verdict log accepts, refuses and gives back, on a plain DuckDB database.

The checked write needs a DuckLake catalog, so a transaction stands in for it here; the
integration tests publish through the real one.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Callable

import pytest

from di_effect_data.contract.compare import CompareResult
from di_effect_data.contract.compare import compare_sources
from di_effect_data.io.storage.ducklake import DuckLakeCommit
from di_effect_data.io.storage.ducklake import run_ducklake_transaction
from di_effect_data.io.storage.lakehouse import verdicts as verdicts_module
from di_effect_data.io.storage.lakehouse.checked_write import StaleCheckError
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.export import DEFAULT_EXPIRY
from di_effect_data.io.storage.lakehouse.verdicts import ensure_verdict_log
from di_effect_data.io.storage.lakehouse.verdicts import last_verdicts
from di_effect_data.io.storage.lakehouse.verdicts import publish_verdicts
from tests._lakehouse import LakeConnection
from tests.unit.di_effect_data.contract.test_compare import DATASET
from tests.unit.di_effect_data.contract.test_compare import K1
from tests.unit.di_effect_data.contract.test_compare import K2
from tests.unit.di_effect_data.contract.test_compare import LEFT
from tests.unit.di_effect_data.contract.test_compare import LEFT_AAPL
from tests.unit.di_effect_data.contract.test_compare import RIGHT
from tests.unit.di_effect_data.contract.test_compare import _claim
from tests.unit.di_effect_data.contract.test_compare import _contract
from tests.unit.di_effect_data.contract.test_compare import _pair

duckdb = pytest.importorskip("duckdb")

# ============================================================================
# Test Data
# ============================================================================

AAPL, MSFT = "AAPL|2026-01-02", "MSFT|2026-01-02"
CLAIMS = "curated.claims"

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def lake(monkeypatch: pytest.MonkeyPatch) -> object:
    """Return a connection with an empty log, in a time zone that is not UTC."""

    def checked(
        connection: object, work: Callable[[object], int], **options: object
    ) -> DuckLakeCommit[int]:
        assert options["tables"] == [CLAIMS]
        assert options["snapshot"] == 3
        assert options["attempts"] == 10
        return run_ducklake_transaction(connection, work)

    monkeypatch.setattr(verdicts_module, "run_checked_write", checked)
    connection = LakeConnection()
    connection.execute("SET TimeZone = 'Asia/Shanghai'")
    ensure_verdict_log(connection)
    return connection


# ============================================================================
# Private Helpers
# ============================================================================


def _judge(as_of: str, *, rule_version: str = "arb-1", **options: object) -> CompareResult:
    """Compare two keys the sources agree on."""
    claims = [
        _claim(f"{source}-{pk}", source, pk, LEFT_AAPL)
        for source in (LEFT, RIGHT)
        for pk in (AAPL, MSFT)
    ]
    return compare_sources(
        _contract(rule_version=rule_version),
        claims,
        left=LEFT,
        right=RIGHT,
        as_of=as_of,
        **options,  # type: ignore[arg-type]
    )


def _publish(
    lake: object, result: CompareResult, *, write: Callable[[object], None] | None = None
) -> int:
    return publish_verdicts(lake, result, tables=[CLAIMS], snapshot=3, write=write).value


def _stored(lake: object) -> tuple[int, int]:
    """Return how many verdict rows and evidence rows the log holds."""
    [(verdicts, evidence)] = lake.execute(  # type: ignore[attr-defined]
        "SELECT (SELECT count(*) FROM lake.lake_verdicts),"
        " (SELECT count(*) FROM lake.lake_compare_evidence)"
    ).fetchall()
    return verdicts, evidence


# ============================================================================
# Tests
# ============================================================================


def test_published_verdicts_are_read_back_as_the_compare_gave_them(lake: object) -> None:
    result = _judge(K1)

    assert _publish(lake, result) == 2

    assert last_verdicts(lake, DATASET, [MSFT, AAPL, "absent"], as_of=K1) == list(result.verdicts)
    assert last_verdicts(lake, DATASET, [AAPL], as_of="2026-01-05T08:59:59") == []
    assert last_verdicts(lake, "quant.other", [AAPL], as_of=K2) == []
    [(reference, detail)] = lake.execute(  # type: ignore[attr-defined]
        "SELECT reference, detail FROM lake.lake_compare_evidence"
    ).fetchall()
    assert {row["evidence_ref"] for row in result.verdicts} == {reference}
    assert json.loads(detail) == result.evidence[0]["detail"]


def test_each_cutoff_reads_its_own_last_verdict(lake: object) -> None:
    first = _judge(K1)
    _publish(lake, first)
    second = _judge(K2, previous_verdicts=last_verdicts(lake, DATASET, [AAPL, MSFT], as_of=K2))
    _publish(lake, second)

    assert last_verdicts(lake, DATASET, [AAPL, MSFT], as_of=K1) == list(first.verdicts)
    assert last_verdicts(lake, DATASET, [AAPL, MSFT], as_of=K2) == list(second.verdicts)
    assert second.verdicts[0]["supersedes"] == first.verdicts[0]["verdict_id"]
    assert _stored(lake) == (4, 2)


def test_the_same_compare_published_again_writes_nothing(lake: object) -> None:
    _publish(lake, _judge(K1))
    rerun = _judge(K1, previous_verdicts=last_verdicts(lake, DATASET, [AAPL, MSFT], as_of=K1))

    assert _publish(lake, rerun) == 0
    assert _stored(lake) == (2, 1)


def test_a_cutoff_written_without_a_leading_zero_keeps_its_place(lake: object) -> None:
    nine, ten = "2026-01-05T9:00:00", "2026-01-05T10:00:00"
    _publish(lake, _judge(nine))

    assert _publish(lake, _judge(nine)) == 0
    previous = last_verdicts(lake, DATASET, [AAPL, MSFT], as_of=ten)
    assert _publish(lake, _judge(ten, previous_verdicts=previous)) == 2


def test_the_log_lives_in_the_catalog_it_is_asked_for(lake: object) -> None:
    lake.execute("ATTACH ':memory:' AS warehouse")  # type: ignore[attr-defined]
    ensure_verdict_log(lake, alias="warehouse")

    publish_verdicts(lake, _judge(K1), tables=[CLAIMS], snapshot=3, alias="warehouse")

    assert _stored(lake) == (0, 0)
    assert len(last_verdicts(lake, DATASET, [AAPL], as_of=K1, alias="warehouse")) == 1


def test_a_value_is_written_in_the_verdicts_transaction(lake: object) -> None:
    lake.execute("CREATE TABLE lake.bars (pk VARCHAR)")  # type: ignore[attr-defined]
    seen: list[tuple[int, int]] = []

    def write(connection: object) -> None:
        seen.append(_stored(connection))
        connection.execute("INSERT INTO lake.bars VALUES ('AAPL')")  # type: ignore[attr-defined]

    _publish(lake, _judge(K1), write=write)

    assert seen == [(2, 1)]
    assert lake.execute("SELECT * FROM lake.bars").fetchall() == [("AAPL",)]  # type: ignore[attr-defined]


def test_a_failed_write_leaves_no_verdict(lake: object) -> None:
    def write(_lake: object) -> None:
        raise KeyError("no such value")

    with pytest.raises(KeyError, match="no such value"):
        _publish(lake, _judge(K1), write=write)

    assert _stored(lake) == (0, 0)


def test_a_repeated_publication_does_not_write_again(lake: object) -> None:
    calls: list[object] = []

    first = _publish(lake, _judge(K1), write=calls.append)
    again = _publish(lake, _judge(K1), write=calls.append)

    assert (first, again, len(calls)) == (2, 0, 1)


def test_two_datasets_whose_ids_and_keys_join_alike_both_publish(lake: object) -> None:
    for dataset, pk in (("a", "b:c"), ("a:b", "c")):
        claims = [_claim(f"{side}-{pk}", side, pk, LEFT_AAPL) for side in (LEFT, RIGHT)]
        contract = {**_contract(), "id": dataset}
        result = compare_sources(contract, claims, left=LEFT, right=RIGHT, as_of=K1)

        assert _publish(lake, result) == 1
        assert _publish(lake, result) == 0


def test_a_cutoff_in_the_future_is_refused(lake: object) -> None:
    with pytest.raises(LakeError, match="2999-01-01T00:00:00 is in the future"):
        _publish(lake, _judge("2999-01-01T00:00:00"))

    assert _stored(lake) == (0, 0)


def test_a_compare_that_did_not_pass_is_not_published(lake: object) -> None:
    blocked = compare_sources(_contract(), _pair(), left=LEFT, right=RIGHT, as_of=K1)

    with pytest.raises(LakeError, match="'block' publishes no verdict"):
        _publish(lake, blocked)

    assert _stored(lake) == (0, 0)


def test_a_replay_under_older_rules_is_not_published(lake: object) -> None:
    with pytest.raises(LakeError, match="replay"):
        _publish(lake, _judge(K2, rules_as_of=K1))

    assert _stored(lake) == (0, 0)


def test_a_compare_judged_without_the_log_is_refused(lake: object) -> None:
    _publish(lake, _judge(K1))

    with pytest.raises(StaleCheckError, match="judged against the verdict None"):
        _publish(lake, _judge(K2))

    assert _stored(lake) == (2, 1)


def test_a_verdict_not_later_than_the_last_one_is_refused(lake: object) -> None:
    _publish(lake, _judge(K2))

    with pytest.raises(LakeError, match=f"already has a verdict known from {K2}"):
        _publish(lake, _judge(K1))

    assert _stored(lake) == (2, 1)


def test_a_second_verdict_at_one_cutoff_is_refused(lake: object) -> None:
    _publish(lake, _judge(K1))
    previous = last_verdicts(lake, DATASET, [AAPL, MSFT], as_of=K1)

    with pytest.raises(LakeError, match=f"already has a verdict known from {K1}"):
        _publish(lake, _judge(K1, rule_version="arb-2", previous_verdicts=previous))

    assert _stored(lake) == (2, 1)


def test_a_stored_id_with_other_content_is_refused(lake: object) -> None:
    result = _judge(K1)
    _publish(lake, result)
    lake.execute(  # type: ignore[attr-defined]
        "UPDATE lake.lake_verdicts SET input_digest = 'sha256:other' WHERE pk = ?", [AAPL]
    )

    with pytest.raises(LakeError, match="already published with other content"):
        _publish(lake, result)

    assert _stored(lake) == (2, 1)


def test_creating_the_log_sets_the_write_discipline() -> None:
    connection = LakeConnection()

    ensure_verdict_log(connection)

    assert connection.options == [
        ("data_inlining_row_limit", "0"),
        ("expire_older_than", f"'{DEFAULT_EXPIRY}'"),
    ]


def test_a_log_that_was_never_created_is_named() -> None:
    connection = duckdb.connect()
    connection.execute("ATTACH ':memory:' AS lake")

    with pytest.raises(LakeError, match="lake_verdicts does not exist"):
        last_verdicts(connection, DATASET, [AAPL], as_of=K1)
