"""Immutable CDC claims and their as-of-k derived view.

Responsibility: Build CDC claims with separate time layers and derive the half-open zipper view
at a knowledge cutoff.
Usage: Use when a CDC stream must answer what was known at a point in time, or apply a late
event without rewriting a published row.
Boundary: Does not read or write storage, checkpoints or metadata.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from datetime import datetime

from di_effect_core.normalize.numbers import normalize_int
from di_effect_data.cdc.events.normalize import Row
from di_effect_data.cdc.events.normalize import normalize_cdc_event
from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.cdc.events.normalize import payload_hash
from di_effect_data.cdc.events.normalize import payload_text
from di_effect_data.cdc.events.timestamps import normalize_provider_time

# ============================================================================
# Types and Constants
# ============================================================================

FAR_FUTURE_TS = "2099-12-31T23:59:59"
FINALITIES = ("final", "provisional")

# ============================================================================
# Public API
# ============================================================================


def build_claim(event: Mapping[str, object]) -> Row:
    """Normalize one CDC event into an immutable claim."""
    normalized = normalize_cdc_event(event)
    op = str(normalized["op"])
    payload = normalized.get("payload")
    source_ts = str(normalized["source_ts"])
    ingest_ts = str(normalized["ingest_ts"])
    known_from = str(normalized.get("known_from") or ingest_ts)
    valid_to_raw = normalized.get("valid_to")
    valid_to = str(valid_to_raw) if valid_to_raw else None
    published_at, published_basis = normalize_provider_time(normalized)
    _check_claim_times(source_ts, valid_to, ingest_ts, known_from)
    return {
        "pk": str(normalized["pk"]),
        "op": op,
        "payload": "" if op == "d" else payload_text(payload),
        "hash": str(normalized.get("hash") or payload_hash(payload)),
        "valid_from": source_ts,
        "valid_to": valid_to,
        "event_time": str(normalized.get("event_time") or source_ts),
        "ingested_at": ingest_ts,
        "known_from": known_from,
        "source_priority": normalize_int(normalized.get("source_priority", 0)),
        "source_position": normalize_int(normalized.get("source_seq", 0)),
        "revision": normalize_int(normalized.get("revision", 0)),
        "finality": normalize_finality(normalized.get("finality")),
        "source_published_at": published_at,
        "source_published_basis": published_basis,
    }


def build_claims(events: Iterable[Mapping[str, object]]) -> list[Row]:
    """Build the claims of a CDC event stream in arrival order."""
    return [build_claim(event) for event in events]


def claims_from_view(rows: Iterable[Mapping[str, object]]) -> list[Row]:
    """Convert derived zipper rows back to claims for a further derivation."""
    claims: list[Row] = []
    for row in rows:
        op = str(row.get("op"))
        payload_value = "" if op == "d" else payload_text(row.get("payload"))
        valid_to = row.get("valid_to_ts")
        claims.append(
            {
                "pk": str(row["pk"]),
                "op": op,
                "payload": payload_value,
                "hash": str(row.get("hash") or payload_hash(None if op == "d" else payload_value)),
                "valid_from": str(row.get("source_ts") or row["valid_from_ts"]),
                "valid_to": None
                if not valid_to or str(valid_to) == FAR_FUTURE_TS
                else str(valid_to),
                "event_time": str(row.get("event_time") or row["valid_from_ts"]),
                "ingested_at": str(row["ingest_ts"]),
                "known_from": str(row.get("known_from") or row["ingest_ts"]),
                "source_priority": normalize_int(row.get("source_priority", 0)),
                "source_position": normalize_int(row.get("source_seq", 0)),
                "revision": normalize_int(row.get("revision", 0)),
                "finality": normalize_finality(row.get("finality")),
                "source_published_at": None,
                "source_published_basis": None,
            }
        )
    return claims


def as_of_view(claims: Iterable[Mapping[str, object]], *, as_of: str | None = None) -> list[Row]:
    """Derive the half-open zipper view of the claims known at a knowledge cutoff."""
    cutoff = parse_ts(as_of) if as_of is not None else None
    grouped: dict[str, list[Mapping[str, object]]] = {}
    for claim in claims:
        if cutoff is not None and parse_ts(str(claim["known_from"])) > cutoff:
            continue
        grouped.setdefault(str(claim["pk"]), []).append(claim)
    rows: list[Row] = []
    for pk in sorted(grouped):
        rows.extend(_derive_key_rows(pk, grouped[pk]))
    return rows


def normalize_finality(value: object) -> str:
    """Validate the finality of a claim."""
    finality = "final" if value is None else str(value).strip().lower()
    if finality not in FINALITIES:
        raise ValueError(f"unsupported finality: {value!r}; expected final or provisional")
    return finality


# ============================================================================
# Private Helpers
# ============================================================================


def _check_claim_times(
    valid_from: str,
    valid_to: str | None,
    ingested_at: str,
    known_from: str,
) -> None:
    start = parse_ts(valid_from)
    if start >= parse_ts(FAR_FUTURE_TS):
        raise ValueError("cdc claim valid_from must be before FAR_FUTURE_TS")
    if valid_to is not None and parse_ts(valid_to) <= start:
        raise ValueError("cdc claim valid_to must be after valid_from")
    if parse_ts(known_from) < parse_ts(ingested_at):
        raise ValueError("cdc claim known_from must not precede ingested_at")


def _derive_key_rows(pk: str, claims: list[Mapping[str, object]]) -> list[Row]:
    """Derive one key's rows from its claims at the latest knowledge time."""
    bounds = {parse_ts(str(claim["valid_from"])) for claim in claims}
    for claim in claims:
        valid_to = claim.get("valid_to")
        if valid_to:
            bounds.add(parse_ts(str(valid_to)))
    starts = sorted(bounds)
    segments: list[tuple[datetime, datetime | None, Mapping[str, object] | None]] = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else None
        winner = _winner_at(claims, start)
        if segments and _same_state(segments[-1][2], winner):
            segments[-1] = (segments[-1][0], end, segments[-1][2])
            continue
        segments.append((start, end, winner))
    rows: list[Row] = []
    for start, end, winner in segments:
        if winner is None:
            continue
        rows.append(_view_row(pk, winner, start, end, len(rows) + 1))
    return rows


def _winner_at(
    claims: list[Mapping[str, object]],
    moment: datetime,
) -> Mapping[str, object] | None:
    """Pick the claim that states the key at a valid-time boundary."""
    covering = [
        claim
        for claim in claims
        if parse_ts(str(claim["valid_from"])) <= moment
        and (claim.get("valid_to") is None or moment < parse_ts(str(claim["valid_to"])))
    ]
    if not covering:
        return None
    return max(covering, key=_claim_rank)


def _claim_rank(
    claim: Mapping[str, object],
) -> tuple[datetime, datetime, int, int, int, int, datetime, str]:
    finality = 1 if str(claim.get("finality") or "final") == "final" else 0
    return (
        parse_ts(str(claim["valid_from"])),
        parse_ts(str(claim["known_from"])),
        normalize_int(claim.get("source_priority", 0)),
        normalize_int(claim.get("revision", 0)),
        normalize_int(claim.get("source_position", 0)),
        finality,
        parse_ts(str(claim["ingested_at"])),
        str(claim.get("payload") or ""),
    )


def _same_state(left: object, right: object) -> bool:
    if not isinstance(left, Mapping) or not isinstance(right, Mapping):
        return left is None and right is None
    return (
        str(left["valid_from"]) == str(right["valid_from"])
        and left.get("payload") == right.get("payload")
        and (left.get("op") == "d") == (right.get("op") == "d")
    )


def _view_row(
    pk: str,
    claim: Mapping[str, object],
    start: datetime,
    end: datetime | None,
    version: int,
) -> Row:
    return {
        "pk": pk,
        "payload": claim["payload"],
        "hash": claim["hash"],
        "op": claim["op"],
        "valid_from_ts": _format_ts(start),
        "valid_to_ts": _format_ts(end) if end is not None else FAR_FUTURE_TS,
        "is_current": end is None,
        "version": version,
        "source_ts": str(claim["valid_from"]),
        "source_seq": normalize_int(claim.get("source_position", 0)),
        "ingest_ts": str(claim["ingested_at"]),
        "known_from": str(claim["known_from"]),
        "source_priority": normalize_int(claim.get("source_priority", 0)),
        "revision": normalize_int(claim.get("revision", 0)),
        "finality": str(claim.get("finality") or "final"),
    }


def _format_ts(value: datetime) -> str:
    return value.strftime("%Y-%m-%dT%H:%M:%S")
