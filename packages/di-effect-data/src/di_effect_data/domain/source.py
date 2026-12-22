"""Data source and licence reference records.

Responsibility: Model data sources, their licence terms and the per-key licence algebra.
Usage: Use when a derivation combines sources and must check its licence constraints.
Boundary: In-memory licence algebra only; no legal interpretation or enforcement.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

SOURCE_KINDS = ("vendor", "correction", "derived")
CLASSIFICATIONS = ("public", "internal", "confidential", "restricted")
FORBIDDEN_TERMS = ("forbid_export", "forbid_redistribution")

# ============================================================================
# Public API
# ============================================================================


@frozen
class Licence:
    """Terms of one licence version."""

    licence_id: str
    version: str
    owner: str
    classification: str
    allowed_purposes: frozenset[str]
    regions: frozenset[str]
    forbidden: frozenset[str] = frozenset()
    forbid_colocation: frozenset[str] = frozenset()
    max_retention_days: int | None = None

    def __attrs_post_init__(self) -> None:
        """Validate the licence identity, classification and terms."""
        _require_text("licence_id", self.licence_id)
        _require_text("version", self.version)
        _require_text("owner", self.owner)
        _require_classification(self.classification)
        if not self.allowed_purposes:
            raise ValueError("licence allowed_purposes must not be empty")
        if not self.regions:
            raise ValueError("licence regions must not be empty")
        unknown = self.forbidden - set(FORBIDDEN_TERMS)
        if unknown:
            raise ValueError(f"unsupported forbidden term: {min(unknown)!r}")
        if self.max_retention_days is not None and self.max_retention_days <= 0:
            raise ValueError("licence max_retention_days must be positive")


@frozen
class DataSource:
    """Identity of a data source and its licence."""

    source_id: str
    kind: str
    owner: str
    licence: Licence

    def __attrs_post_init__(self) -> None:
        """Validate the source identity and kind."""
        _require_text("source_id", self.source_id)
        if self.kind not in SOURCE_KINDS:
            raise ValueError(f"unsupported source kind: {self.kind!r}")
        _require_text("owner", self.owner)


def join_classification(left: str, right: str) -> str:
    """Return the least upper bound of two classifications."""
    return CLASSIFICATIONS[max(_rank(left), _rank(right))]


def combine_licences(sources: Iterable[DataSource]) -> Licence:
    """Combine the licences of a derivation by the per-key algebra."""
    items = list(sources)
    if not items:
        raise ValueError("licence combination needs at least one source")
    _check_colocation(items)
    purposes = set.intersection(*(set(item.licence.allowed_purposes) for item in items))
    if not purposes:
        raise ValueError("licence combination has no allowed purpose")
    regions = set.intersection(*(set(item.licence.regions) for item in items))
    if not regions:
        raise ValueError("licence combination has no allowed region")
    forbidden = set.union(*(set(item.licence.forbidden) for item in items))
    colocation = set.union(*(set(item.licence.forbid_colocation) for item in items))
    classification = items[0].licence.classification
    for item in items[1:]:
        classification = join_classification(classification, item.licence.classification)
    retention = _minimum_retention(item.licence.max_retention_days for item in items)
    return Licence(
        licence_id="combined:" + "+".join(item.licence.licence_id for item in items),
        version="+".join(item.licence.version for item in items),
        owner="+".join(dict.fromkeys(item.licence.owner for item in items)),
        classification=classification,
        allowed_purposes=frozenset(purposes),
        regions=frozenset(regions),
        forbidden=frozenset(forbidden),
        forbid_colocation=frozenset(colocation),
        max_retention_days=retention,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _check_colocation(items: list[DataSource]) -> None:
    for item in items:
        others = {other.source_id for other in items if other.source_id != item.source_id}
        clash = set(item.licence.forbid_colocation) & others
        if clash:
            raise ValueError(f"licence co-location conflict: {item.source_id} forbids {min(clash)}")


def _minimum_retention(values: Iterable[int | None]) -> int | None:
    bounded = [value for value in values if value is not None]
    return min(bounded) if bounded else None


def _rank(name: str) -> int:
    _require_classification(name)
    return CLASSIFICATIONS.index(name)


def _require_classification(name: str) -> None:
    if name not in CLASSIFICATIONS:
        raise ValueError(f"unsupported classification: {name!r}")


def _require_text(name: str, value: str) -> None:
    if not value.strip():
        raise ValueError(f"{name} must be non-empty text")
