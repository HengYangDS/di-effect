"""CDC event timestamp helpers.

Responsibility: Validate and extract required CDC timestamps and the optional provider time.
Usage: Import when CDC event/state modules depend on `source_ts`, `ingest_ts` and provider time.
Boundary: No event normalization, sorting, or checkpoint persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

# ============================================================================
# Types and Constants
# ============================================================================

SOURCE_PUBLISHED_BASES = (
    "provider_field",
    "provider_metadata",
    "ingest_fallback",
    "unknown",
    "not_applicable",
)

# ============================================================================
# Public API
# ============================================================================


def require_source_ts(event: Mapping[str, object]) -> str:
    """Require a CDC source timestamp."""
    value = event.get("source_ts")
    if value:
        return str(value)
    raise ValueError("cdc event missing source_ts")


def require_ingest_ts(event: Mapping[str, object]) -> str:
    """Require the arrival time of a CDC event."""
    value = event.get("ingest_ts")
    if value:
        return str(value)
    raise ValueError("cdc event missing ingest_ts")


def normalize_provider_time(event: Mapping[str, object]) -> tuple[str | None, str | None]:
    """Validate an optional provider time and its declared basis.

    A provider time requires a basis; a null time may carry one; neither is invented.
    """
    published_raw = event.get("source_published_at")
    basis_raw = event.get("source_published_basis")
    published = str(published_raw) if published_raw else None
    basis = str(basis_raw).strip().lower() if basis_raw else None
    if basis is not None and basis not in SOURCE_PUBLISHED_BASES:
        raise ValueError(
            f"unsupported source_published_basis: {basis_raw!r}; expected one of "
            + ", ".join(SOURCE_PUBLISHED_BASES)
        )
    if published is not None and basis is None:
        raise ValueError("cdc event source_published_at requires source_published_basis")
    return published, basis
