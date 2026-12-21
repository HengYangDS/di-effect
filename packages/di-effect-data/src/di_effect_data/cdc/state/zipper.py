"""CDC zipper table operations.

Responsibility: Build zipper rows and apply CDC event streams as the derived view of an
immutable claims table.
Usage: Use to generate or update PIT zipper tables.
Boundary: Does not validate sources beyond normalization.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping

from di_effect_data.cdc.events.normalize import Row
from di_effect_data.cdc.state.claims import FAR_FUTURE_TS
from di_effect_data.cdc.state.claims import as_of_view
from di_effect_data.cdc.state.claims import build_claims
from di_effect_data.cdc.state.claims import claims_from_view

# ============================================================================
# Public API
# ============================================================================


def build_zipper_row(  # noqa: PLR0913
    pk: str,
    payload: str,
    *,
    source_ts: str,
    source_seq: int,
    ingest_ts: str,
    op: str,
    version: int,
    valid_to_ts: str = FAR_FUTURE_TS,
    is_current: bool,
    payload_hash_value: str | None = None,
    known_from: str | None = None,
    source_priority: int = 0,
    revision: int = 0,
    finality: str = "final",
) -> Row:
    """Build a zipper table row."""
    row: Row = {
        "pk": pk,
        "payload": payload,
        "valid_from_ts": source_ts,
        "valid_to_ts": valid_to_ts,
        "is_current": is_current,
        "version": version,
        "op": op,
        "source_ts": source_ts,
        "source_seq": source_seq,
        "ingest_ts": ingest_ts,
        "known_from": known_from or ingest_ts,
        "source_priority": source_priority,
        "revision": revision,
        "finality": finality,
    }
    if payload_hash_value is not None:
        row["hash"] = payload_hash_value
    return row


def merge_cdc_events(events: Iterable[Mapping[str, object]]) -> list[Row]:
    """Merge CDC events into the zipper view derived from their claims."""
    return as_of_view(build_claims(events))


def apply_cdc_events(
    existing_rows: Iterable[Mapping[str, object]],
    events: Iterable[Mapping[str, object]],
) -> list[Row]:
    """Apply CDC events to an existing zipper view through the shared derivation."""
    claims = claims_from_view(existing_rows) + build_claims(events)
    return as_of_view(claims)
