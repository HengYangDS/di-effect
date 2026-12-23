"""Tests for the claims table: what it gives back, stores once and refuses, on plain DuckDB."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.contract.claims import build_correction
from di_effect_data.io.storage.lakehouse.claims import append_claims
from di_effect_data.io.storage.lakehouse.claims import ensure_claims_table
from di_effect_data.io.storage.lakehouse.claims import read_claims
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from tests.unit.di_effect_data.contract.test_compare import DAY_END
from tests.unit.di_effect_data.contract.test_compare import DAY_START
from tests.unit.di_effect_data.contract.test_compare import K2
from tests.unit.di_effect_data.contract.test_compare import LEFT
from tests.unit.di_effect_data.contract.test_compare import LEFT_AAPL
from tests.unit.di_effect_data.contract.test_compare import RIGHT_AAPL
from tests.unit.di_effect_data.contract.test_compare import _claim
from tests.unit.di_effect_data.contract.test_compare import _correction
from tests.unit.di_effect_data.contract.test_compare import _pair

duckdb = pytest.importorskip("duckdb")

# ============================================================================
# Test Data
# ============================================================================

TABLE = "raw.bar_claims"

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def lake() -> object:
    """Return a connection with an empty claims table, in a time zone that is not UTC."""
    connection = duckdb.connect()
    connection.execute("ATTACH ':memory:' AS lake")
    connection.execute("SET TimeZone = 'Asia/Shanghai'")
    ensure_claims_table(connection, TABLE)
    return connection


# ============================================================================
# Private Helpers
# ============================================================================


def _day(lake: object) -> list[dict[str, object]]:
    return read_claims(lake, TABLE, valid_from=DAY_START, valid_to=DAY_END)


# ============================================================================
# Tests
# ============================================================================


def test_a_day_is_read_back_with_its_corrections(lake: object) -> None:
    correction = build_correction(_correction(valid_from=None), published_at=K2)
    next_day = {**_claim("next", LEFT, "AAPL|2026-01-03", LEFT_AAPL), "valid_from": DAY_END}
    next_day["valid_to"] = None

    commit = append_claims(lake, TABLE, [*_pair(), correction, next_day])

    assert (commit.value, commit.attempts) == (6, 1)
    assert _day(lake) == sorted([*_pair(), correction], key=lambda row: str(row["claim_id"]))
    assert read_claims(lake, TABLE, valid_from=DAY_END, valid_to="2026-01-04T00:00:00") == [
        next_day
    ]


def test_a_claim_that_arrives_again_keeps_its_first_times(lake: object) -> None:
    append_claims(lake, TABLE, _pair())
    later = [{**claim, "ingested_at": K2, "known_from": K2} for claim in _pair()]
    new = _claim("left-GOOG", LEFT, "GOOG|2026-01-02", LEFT_AAPL, known_from=K2)

    assert append_claims(lake, TABLE, later).value == 0
    assert append_claims(lake, TABLE, [*later, new, new]).value == 1
    assert _day(lake) == sorted([*_pair(), new], key=lambda row: str(row["claim_id"]))


def test_a_stored_id_with_other_content_is_refused(lake: object) -> None:
    first, *_rest = _pair()
    append_claims(lake, TABLE, [first])
    new = _claim("left-GOOG", LEFT, "GOOG|2026-01-02", LEFT_AAPL)
    changed = _claim(str(first["claim_id"]), LEFT, str(first["pk"]), RIGHT_AAPL)

    with pytest.raises(LakeError, match="claim left-AAPL is already given with another payload"):
        append_claims(lake, TABLE, [new, changed])
    with pytest.raises(LakeError, match="claim left-AAPL is already given with another payload"):
        append_claims(lake, TABLE, [new, first, changed])

    assert _day(lake) == [first]


def test_no_claims_store_nothing(lake: object) -> None:
    assert append_claims(lake, TABLE, []).value == 0
    assert _day(lake) == []


@pytest.mark.parametrize("table", ["claims", "a.b.c", "raw.claims; DROP"])
def test_an_unusable_table_name_is_refused(lake: object, table: str) -> None:
    with pytest.raises(ValueError, match="claims table"):
        append_claims(lake, table, _pair())


def test_a_table_that_was_never_created_is_named(lake: object) -> None:
    with pytest.raises(LakeError, match="absent does not exist"):
        read_claims(lake, "raw.absent", valid_from=DAY_START, valid_to=DAY_END)
