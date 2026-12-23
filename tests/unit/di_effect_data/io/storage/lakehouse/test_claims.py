"""Tests for the claims table: what it gives back, stores once and refuses, on plain DuckDB."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.contract.claims import build_correction
from di_effect_data.io.storage.lakehouse.claims import append_claims
from di_effect_data.io.storage.lakehouse.claims import claim_keys
from di_effect_data.io.storage.lakehouse.claims import ensure_claims_table
from di_effect_data.io.storage.lakehouse.claims import read_claims
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.export import DEFAULT_EXPIRY
from tests._lakehouse import LakeConnection
from tests.unit.di_effect_data.contract.test_compare import K2
from tests.unit.di_effect_data.contract.test_compare import LEFT
from tests.unit.di_effect_data.contract.test_compare import LEFT_AAPL
from tests.unit.di_effect_data.contract.test_compare import RIGHT_AAPL
from tests.unit.di_effect_data.contract.test_compare import _claim
from tests.unit.di_effect_data.contract.test_compare import _correction
from tests.unit.di_effect_data.contract.test_compare import _pair

pytest.importorskip("duckdb")

# Test Data
# ============================================================================

TABLE = "raw.bar_claims"
AAPL, MSFT = "AAPL|2026-01-02", "MSFT|2026-01-02"

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def lake() -> object:
    """Return a connection with an empty claims table, in a time zone that is not UTC."""
    connection = LakeConnection()
    connection.execute("SET TimeZone = 'Asia/Shanghai'")
    ensure_claims_table(connection, TABLE)
    return connection


# ============================================================================
# Private Helpers
# ============================================================================


def _by_id(claims: list[dict[str, object]]) -> list[dict[str, object]]:
    return sorted(claims, key=lambda row: str(row["claim_id"]))


# ============================================================================
# Tests
# ============================================================================


def test_the_claims_of_the_keys_are_read_back_as_they_were_built(lake: object) -> None:
    correction = build_correction(_correction(valid_from=None), published_at=K2)
    other = {**_claim("next", LEFT, "AAPL|2026-01-03", LEFT_AAPL), "valid_to": None}

    commit = append_claims(lake, TABLE, [*_pair(), correction, other])

    assert (commit.value, commit.attempts) == (6, 1)
    assert claim_keys(lake, TABLE) == [AAPL, "AAPL|2026-01-03", MSFT]
    assert read_claims(lake, TABLE, [AAPL, MSFT]) == _by_id([*_pair(), correction])
    assert read_claims(lake, TABLE, ["AAPL|2026-01-03", "absent"]) == [other]


def test_a_revocation_under_another_key_is_read_with_the_claim_it_cancels(lake: object) -> None:
    correction = build_correction(_correction(), published_at=K2)
    revocation = build_correction(
        _correction(
            claim_id="revoke",
            pk=MSFT,
            content_type="ignore",
            payload=None,
            revokes="corr-AAPL",
            idempotency_key="corr-key-2",
        ),
        published_at=K2,
    )
    append_claims(lake, TABLE, [*_pair(), correction, revocation])

    ids = [row["claim_id"] for row in read_claims(lake, TABLE, [AAPL])]

    assert ids == ["corr-AAPL", "left-AAPL", "revoke", "right-AAPL"]


def test_a_claim_that_arrives_again_keeps_its_first_times(lake: object) -> None:
    append_claims(lake, TABLE, _pair())
    later = [{**claim, "ingested_at": K2, "known_from": K2} for claim in _pair()]
    new = _claim("left-GOOG", LEFT, "GOOG|2026-01-02", LEFT_AAPL, known_from=K2)

    assert append_claims(lake, TABLE, later).value == 0
    assert append_claims(lake, TABLE, [*later, new, new]).value == 1
    assert read_claims(lake, TABLE, claim_keys(lake, TABLE)) == _by_id([*_pair(), new])


def test_a_stored_id_with_other_content_is_refused(lake: object) -> None:
    first, *_rest = _pair()
    append_claims(lake, TABLE, [first])
    new = _claim("left-GOOG", LEFT, "GOOG|2026-01-02", LEFT_AAPL)
    changed = _claim(str(first["claim_id"]), LEFT, str(first["pk"]), RIGHT_AAPL)

    with pytest.raises(LakeError, match="claim left-AAPL is already given with another payload"):
        append_claims(lake, TABLE, [new, changed])
    with pytest.raises(LakeError, match="claim left-AAPL is already given with another payload"):
        append_claims(lake, TABLE, [new, first, changed])

    assert read_claims(lake, TABLE, claim_keys(lake, TABLE)) == [first]


def test_creating_a_claims_table_sets_the_write_discipline() -> None:
    connection = LakeConnection()

    ensure_claims_table(connection, TABLE)

    assert connection.options == [
        ("data_inlining_row_limit", "0"),
        ("expire_older_than", f"'{DEFAULT_EXPIRY}'"),
    ]


def test_no_claims_store_nothing(lake: object) -> None:
    assert append_claims(lake, TABLE, []).value == 0
    assert claim_keys(lake, TABLE) == []


@pytest.mark.parametrize("table", ["claims", "raw.b.c", "raw.claims; DROP"])
def test_an_unusable_table_name_is_refused(lake: object, table: str) -> None:
    with pytest.raises(ValueError, match="claims table"):
        append_claims(lake, table, _pair())


def test_a_claims_table_outside_the_raw_namespace_is_refused(lake: object) -> None:
    with pytest.raises(LakeError, match="kept in the raw namespace, not in 'curated'"):
        ensure_claims_table(lake, "curated.claims")

    tables = lake.execute("SELECT schema_name FROM duckdb_tables()").fetchall()  # type: ignore[attr-defined]
    assert tables == [("raw",)]


def test_a_table_that_was_never_created_is_named(lake: object) -> None:
    with pytest.raises(LakeError, match="absent does not exist"):
        read_claims(lake, "raw.absent", [AAPL])
