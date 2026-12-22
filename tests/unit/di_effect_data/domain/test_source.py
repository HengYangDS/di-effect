"""Tests for data sources, licences and the per-key licence algebra."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.domain.source import DataSource
from di_effect_data.domain.source import Licence
from di_effect_data.domain.source import combine_licences
from di_effect_data.domain.source import join_classification

# ============================================================================
# Private Helpers
# ============================================================================


def _licence(
    licence_id: str,
    *,
    classification: str = "internal",
    purposes: frozenset[str] = frozenset({"research", "trading"}),
    regions: frozenset[str] = frozenset({"CN", "HK"}),
    forbidden: frozenset[str] = frozenset(),
    colocation: frozenset[str] = frozenset(),
    retention: int | None = None,
) -> Licence:
    return Licence(
        licence_id=licence_id,
        version="1.0",
        owner="owner-" + licence_id,
        classification=classification,
        allowed_purposes=purposes,
        regions=regions,
        forbidden=forbidden,
        forbid_colocation=colocation,
        max_retention_days=retention,
    )


def _source(source_id: str, licence: Licence) -> DataSource:
    return DataSource(source_id=source_id, kind="vendor", owner=licence.owner, licence=licence)


# ============================================================================
# Tests
# ============================================================================


def test_combine_licences_unions_prohibitions_and_intersects_purposes() -> None:
    left = _licence(
        "a",
        purposes=frozenset({"research", "trading"}),
        regions=frozenset({"CN", "HK"}),
        forbidden=frozenset({"forbid_export"}),
    )
    right = _licence(
        "b",
        purposes=frozenset({"trading", "audit"}),
        regions=frozenset({"HK", "SG"}),
        forbidden=frozenset({"forbid_redistribution"}),
    )

    combined = combine_licences([_source("left", left), _source("right", right)])

    assert combined.forbidden == frozenset({"forbid_export", "forbid_redistribution"})
    assert combined.allowed_purposes == frozenset({"trading"})
    assert combined.regions == frozenset({"HK"})


def test_combine_licences_takes_the_minimum_retention_and_the_join_classification() -> None:
    left = _licence("a", classification="internal", retention=365)
    right = _licence("b", classification="confidential", retention=90)
    unbounded = _licence("c", classification="public", retention=None)

    combined = combine_licences(
        [_source("left", left), _source("right", right), _source("c", unbounded)]
    )

    assert combined.max_retention_days == 90
    assert combined.classification == "confidential"
    assert join_classification("public", "restricted") == "restricted"
    assert combine_licences([_source("c", unbounded)]).max_retention_days is None


def test_combine_licences_refuses_an_empty_purpose_intersection() -> None:
    left = _licence("a", purposes=frozenset({"research"}))
    right = _licence("b", purposes=frozenset({"audit"}))

    with pytest.raises(ValueError, match="no allowed purpose"):
        combine_licences([_source("left", left), _source("right", right)])


def test_combine_licences_refuses_an_empty_region_intersection() -> None:
    left = _licence("a", regions=frozenset({"CN"}))
    right = _licence("b", regions=frozenset({"US"}))

    with pytest.raises(ValueError, match="no allowed region"):
        combine_licences([_source("left", left), _source("right", right)])


def test_combine_licences_refuses_a_colocation_conflict() -> None:
    left = _licence("a", colocation=frozenset({"right"}))
    right = _licence("b")

    with pytest.raises(ValueError, match="co-location"):
        combine_licences([_source("left", left), _source("right", right)])


def test_licence_and_source_records_refuse_invalid_values() -> None:
    with pytest.raises(ValueError, match="classification"):
        _licence("a", classification="secret")
    with pytest.raises(ValueError, match="forbidden term"):
        _licence("a", forbidden=frozenset({"forbid_research"}))
    with pytest.raises(ValueError, match="max_retention_days"):
        _licence("a", retention=0)
    with pytest.raises(ValueError, match="at least one source"):
        combine_licences([])
    with pytest.raises(ValueError, match="source kind"):
        DataSource(source_id="x", kind="scraped", owner="o", licence=_licence("a"))
