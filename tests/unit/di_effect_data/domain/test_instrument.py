"""Tests for instrument, alias and issuer reference records."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.domain.instrument import Instrument
from di_effect_data.domain.instrument import InstrumentAlias
from di_effect_data.domain.instrument import Issuer
from di_effect_data.domain.instrument import resolve_alias

# ============================================================================
# Tests
# ============================================================================


def test_resolve_alias_returns_the_instrument_valid_at_the_time() -> None:
    aliases = [
        InstrumentAlias(
            instrument_id="inst-aapl",
            source="vendor",
            code="AAPL.US",
            valid_from="2026-01-01T00:00:00",
            valid_to="2026-06-01T00:00:00",
            known_from="2026-01-02T00:00:00",
        ),
        InstrumentAlias(
            instrument_id="inst-aapl-new",
            source="vendor",
            code="AAPL.US",
            valid_from="2026-06-01T00:00:00",
            valid_to=None,
            known_from="2026-01-02T00:00:00",
        ),
    ]

    assert (
        resolve_alias(
            aliases,
            source="vendor",
            code="AAPL.US",
            valid_at="2026-03-01T00:00:00",
            known_at="2026-03-01T00:00:00",
        )
        == "inst-aapl"
    )
    assert (
        resolve_alias(
            aliases,
            source="vendor",
            code="AAPL.US",
            valid_at="2026-07-01T00:00:00",
            known_at="2026-07-01T00:00:00",
        )
        == "inst-aapl-new"
    )
    assert (
        resolve_alias(
            aliases,
            source="vendor",
            code="UNKNOWN",
            valid_at="2026-03-01T00:00:00",
            known_at="2026-03-01T00:00:00",
        )
        is None
    )


def test_a_later_known_alias_changes_only_the_later_read() -> None:
    original = InstrumentAlias(
        instrument_id="inst-aapl",
        source="vendor",
        code="AAPL.US",
        valid_from="2026-01-01T00:00:00",
        valid_to="2026-03-01T00:00:00",
        known_from="2026-01-02T00:00:00",
    )
    retroactive = InstrumentAlias(
        instrument_id="inst-aapl",
        source="vendor",
        code="AAPL.US",
        valid_from="2026-01-01T00:00:00",
        valid_to="2026-06-01T00:00:00",
        known_from="2026-04-01T00:00:00",
    )
    aliases = [original, retroactive]

    assert (
        resolve_alias(
            aliases,
            source="vendor",
            code="AAPL.US",
            valid_at="2026-04-15T00:00:00",
            known_at="2026-03-15T00:00:00",
        )
        is None
    )
    assert (
        resolve_alias(
            aliases,
            source="vendor",
            code="AAPL.US",
            valid_at="2026-04-15T00:00:00",
            known_at="2026-04-15T00:00:00",
        )
        == "inst-aapl"
    )


def test_records_refuse_empty_identity_text() -> None:
    with pytest.raises(ValueError, match="instrument_id"):
        Instrument(
            instrument_id="",
            symbol="AAPL",
            market="US",
            currency="USD",
            instrument_class="equity",
        )
    with pytest.raises(ValueError, match="instrument_class"):
        Instrument(
            instrument_id="inst-aapl",
            symbol="AAPL",
            market="US",
            currency="USD",
            instrument_class="warrant",
        )
    with pytest.raises(ValueError, match="legal_name"):
        Issuer(issuer_id="iss-1", legal_name=" ", jurisdiction="US")
    with pytest.raises(ValueError, match="valid_to"):
        InstrumentAlias(
            instrument_id="inst-aapl",
            source="vendor",
            code="AAPL.US",
            valid_from="2026-03-01T00:00:00",
            valid_to="2026-01-01T00:00:00",
            known_from="2026-01-02T00:00:00",
        )


def test_overlapping_aliases_choose_the_later_known_correction() -> None:
    earlier = InstrumentAlias(
        instrument_id="inst-aapl",
        source="vendor",
        code="AAPL.US",
        valid_from="2026-01-01T00:00:00",
        valid_to=None,
        known_from="2026-01-02T00:00:00",
    )
    corrected = InstrumentAlias(
        instrument_id="inst-aapl-new",
        source="vendor",
        code="AAPL.US",
        valid_from="2026-01-01T00:00:00",
        valid_to=None,
        known_from="2026-04-01T00:00:00",
    )
    aliases = [earlier, corrected]

    assert (
        resolve_alias(
            aliases,
            source="vendor",
            code="AAPL.US",
            valid_at="2026-04-15T00:00:00",
            known_at="2026-03-15T00:00:00",
        )
        == "inst-aapl"
    )
    assert (
        resolve_alias(
            aliases,
            source="vendor",
            code="AAPL.US",
            valid_at="2026-04-15T00:00:00",
            known_at="2026-04-15T00:00:00",
        )
        == "inst-aapl-new"
    )


def test_instrument_refuses_a_non_positive_lot_size() -> None:
    with pytest.raises(ValueError, match="lot_size"):
        Instrument(
            instrument_id="inst-aapl",
            symbol="AAPL",
            market="US",
            currency="USD",
            instrument_class="equity",
            lot_size=0,
        )
