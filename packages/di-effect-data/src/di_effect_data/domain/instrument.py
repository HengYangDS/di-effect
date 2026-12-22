"""Instrument, alias and issuer reference records.

Responsibility: Model instruments, source code aliases and issuers with validated identities.
Usage: Use when resolving a source code to an instrument at a validity time and a knowledge time.
Boundary: In-memory reference records only; no storage, catalog or market lookup.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

from attrs import frozen

from di_effect_data.cdc.events.normalize import parse_ts

# ============================================================================
# Types and Constants
# ============================================================================

INSTRUMENT_CLASSES = (
    "equity",
    "etf",
    "fund",
    "future",
    "option",
    "bond",
    "index",
    "fx",
    "crypto",
    "other",
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class Issuer:
    """Legal entity behind instruments."""

    issuer_id: str
    legal_name: str
    jurisdiction: str
    lei: str | None = None

    def __attrs_post_init__(self) -> None:
        """Validate the issuer identity."""
        _require_text("issuer_id", self.issuer_id)
        _require_text("legal_name", self.legal_name)
        _require_text("jurisdiction", self.jurisdiction)
        if self.lei is not None:
            _require_text("lei", self.lei)


@frozen
class Instrument:
    """Tradable identity and its attributes."""

    instrument_id: str
    symbol: str
    market: str
    currency: str
    instrument_class: str
    issuer_id: str | None = None
    lot_size: int = 1

    def __attrs_post_init__(self) -> None:
        """Validate the instrument identity and class."""
        _require_text("instrument_id", self.instrument_id)
        _require_text("symbol", self.symbol)
        _require_text("market", self.market)
        _require_text("currency", self.currency)
        if self.instrument_class not in INSTRUMENT_CLASSES:
            raise ValueError(f"unsupported instrument_class: {self.instrument_class!r}")
        if self.issuer_id is not None:
            _require_text("issuer_id", self.issuer_id)
        if self.lot_size <= 0:
            raise ValueError("instrument lot_size must be positive")


@frozen
class InstrumentAlias:
    """Source code mapping with a supplier validity interval and a knowledge time."""

    instrument_id: str
    source: str
    code: str
    valid_from: str
    valid_to: str | None
    known_from: str

    def __attrs_post_init__(self) -> None:
        """Validate the alias identity and its validity interval."""
        _require_text("instrument_id", self.instrument_id)
        _require_text("source", self.source)
        _require_text("code", self.code)
        start = parse_ts(self.valid_from)
        if self.valid_to is not None and parse_ts(self.valid_to) <= start:
            raise ValueError("alias valid_to must be after valid_from")
        parse_ts(self.known_from)


def resolve_alias(
    aliases: Iterable[InstrumentAlias],
    *,
    source: str,
    code: str,
    valid_at: str,
    known_at: str,
) -> str | None:
    """Return the instrument of the alias known at known_at and valid at valid_at."""
    valid_moment = parse_ts(valid_at)
    known_moment = parse_ts(known_at)
    candidates = [
        alias
        for alias in aliases
        if alias.source == source
        and alias.code == code
        and parse_ts(alias.known_from) <= known_moment
        and parse_ts(alias.valid_from) <= valid_moment
        and (alias.valid_to is None or valid_moment < parse_ts(alias.valid_to))
    ]
    if not candidates:
        return None
    winner = max(
        candidates,
        key=lambda alias: (
            parse_ts(alias.known_from),
            parse_ts(alias.valid_from),
            alias.instrument_id,
        ),
    )
    return winner.instrument_id


# ============================================================================
# Private Helpers
# ============================================================================


def _require_text(name: str, value: str) -> None:
    if not value.strip():
        raise ValueError(f"{name} must be non-empty text")
