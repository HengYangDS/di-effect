"""Run manifest and cut vectors.

Responsibility: Record one run's cut vector, knowledge cutoff, rules time, contract version, read
mode, table digests and identity as an immutable manifest, and require a recorded cut to equal
the manifest item by item.
Usage: Build a ``RunManifest`` before a pinned run and pass its ``Cut`` to pin registration and
the pinned read.
Boundary: No catalog, connection or registry access.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import re
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import datetime

from attrs import field
from attrs import frozen

from di_effect_data.contract.dataset import READ_MODES
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier

# ============================================================================
# Types and Constants
# ============================================================================

_TABLE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?\Z")
_HEX = re.compile(r"[0-9a-f]{64}\Z")
_FILE_ROW_FIELDS = 3


def _aware(value: object) -> datetime:
    """Return a timezone-aware datetime from a datetime or ISO text, else refuse."""
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            raise ValueError(f"time must be ISO text, not {value!r}") from None
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"time must be a timezone-aware datetime, not {value!r}")
    return value


def _snapshot_id(value: object) -> int:
    """Return a non-negative snapshot id, else refuse."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"snapshot_id must be a non-negative integer, not {value!r}")
    return value


# ============================================================================
# Public API
# ============================================================================


@frozen
class CutEntry:
    """One catalog's pin in the run's cut vector.

    Attributes:
        catalog: The catalog's plain name.
        snapshot_id: The non-negative catalog snapshot the run pins.
        commit_ts: The catalog's commit time for that snapshot, timezone-aware.
    """

    catalog: str
    snapshot_id: int
    commit_ts: datetime = field(converter=_aware)

    def __attrs_post_init__(self) -> None:
        """Refuse a cut entry the manifest cannot state."""
        plain_identifier(self.catalog, field="catalog")
        _snapshot_id(self.snapshot_id)


@frozen
class Cut:
    """A run's full cut: one entry per catalog, each catalog named once.

    Attributes:
        entries: The catalog pins, in any order.
    """

    entries: tuple[CutEntry, ...] = field(converter=tuple)

    def __attrs_post_init__(self) -> None:
        """Refuse an empty cut, a non-entry item or a repeated catalog."""
        if not self.entries:
            raise ValueError("a cut must name at least one catalog")
        if any(not isinstance(entry, CutEntry) for entry in self.entries):
            raise ValueError("a cut entry must be a CutEntry")
        catalogs = [entry.catalog for entry in self.entries]
        repeated = sorted({name for name in catalogs if catalogs.count(name) > 1})
        if repeated:
            raise ValueError(f"a cut names a catalog twice: {repeated}")

    def entry(self, catalog: str) -> CutEntry:
        """Return the cut entry of that catalog."""
        for entry in self.entries:
            if entry.catalog == catalog:
                return entry
        raise KeyError(catalog)


@frozen
class TableDigest:
    """The digest of one table's snapshot file list.

    Attributes:
        catalog: The catalog the table lives in.
        table: The table's name, optionally qualified by its schema.
        digest: The lowercase hex SHA-256 of the sorted ``(path, size, row_count)`` list.
    """

    catalog: str
    table: str
    digest: str

    def __attrs_post_init__(self) -> None:
        """Refuse a digest that does not name a table or hash."""
        plain_identifier(self.catalog, field="catalog")
        if not isinstance(self.table, str) or _TABLE.match(self.table) is None:
            raise ValueError(
                f"table must be a plain or schema-qualified identifier, not {self.table!r}"
            )
        if not isinstance(self.digest, str) or _HEX.match(self.digest) is None:
            raise ValueError("digest must be a lowercase hex SHA-256")


@frozen
class RunManifest:
    """The immutable record of one run's cut and identity.

    Attributes:
        run_id: The run's non-empty identifier.
        cut: The full cut vector the run pinned.
        knowledge_cutoff: The knowledge time the run read at, timezone-aware.
        rules_as_of: The rules time the run applied, timezone-aware.
        contract_version: The version of the contract the run used.
        read_mode: One of ``READ_MODES``.
        table_digests: The digest of each table's snapshot file list.
        subject: Who the run answered for.
        actor: Who the run ran as.
        policy_version: The policy version in force.
        approval_id: The approval the run carries.
    """

    run_id: str
    cut: Cut
    knowledge_cutoff: datetime = field(converter=_aware)
    rules_as_of: datetime = field(converter=_aware)
    contract_version: str
    read_mode: str
    table_digests: tuple[TableDigest, ...] = field(converter=tuple)
    subject: str
    actor: str
    policy_version: str
    approval_id: str

    def __attrs_post_init__(self) -> None:
        """Refuse a manifest missing a required field or naming a digest twice."""
        for name in (
            "run_id",
            "contract_version",
            "subject",
            "actor",
            "policy_version",
            "approval_id",
        ):
            _text(getattr(self, name), name)
        if self.read_mode not in READ_MODES:
            raise ValueError(f"read_mode must be one of {READ_MODES}, not {self.read_mode!r}")
        if not self.table_digests:
            raise ValueError("a manifest needs at least one table digest")
        if any(not isinstance(item, TableDigest) for item in self.table_digests):
            raise ValueError("a table digest must be a TableDigest")
        keys = [(item.catalog, item.table) for item in self.table_digests]
        if len(set(keys)) != len(keys):
            raise ValueError("a manifest names a table digest twice")
        catalogs = {entry.catalog for entry in self.cut.entries}
        if any(item.catalog not in catalogs for item in self.table_digests):
            raise ValueError("a table digest names a catalog not in the cut")


def table_digest(files: Iterable[Sequence[object]]) -> str:
    """Return the SHA-256 of a snapshot's sorted ``(path, size, row_count)`` file list."""
    rows = [_file_row(row) for row in files]
    paths = [row[0] for row in rows]
    if len(set(paths)) != len(paths):
        raise ValueError("a file list names a path twice")
    lines = [f"{path}\t{size}\t{count}" for path, size, count in sorted(rows)]
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def require_recorded_cut(cut: Cut, recorded: Sequence[Mapping[str, object]]) -> None:
    """Refuse a recorded cut that differs from the manifest's cut item by item.

    Raises:
        LakeError: A catalog is missing or extra, or a snapshot id or commit time differs.
    """
    seen: dict[str, tuple[int, datetime]] = {}
    for index, item in enumerate(recorded):
        if not isinstance(item, Mapping):
            raise LakeError(f"recorded cut entry {index} must be a mapping")
        catalog = item.get("catalog")
        if not isinstance(catalog, str) or not catalog:
            raise LakeError(f"recorded cut entry {index} names no catalog")
        if catalog in seen:
            raise LakeError(f"recorded cut names catalog {catalog!r} twice")
        seen[catalog] = (_snapshot_id(item.get("snapshot_id")), _aware(item.get("commit_ts")))
    expected = {entry.catalog: entry for entry in cut.entries}
    missing = sorted(set(expected) - set(seen))
    extra = sorted(set(seen) - set(expected))
    if missing:
        raise LakeError(f"recorded cut is missing catalog {missing[0]!r}")
    if extra:
        raise LakeError(f"recorded cut names catalog {extra[0]!r} not in the manifest")
    for catalog, entry in expected.items():
        snapshot_id, commit_ts = seen[catalog]
        if snapshot_id != entry.snapshot_id:
            raise LakeError(
                f"recorded cut for {catalog!r} has snapshot {snapshot_id}, not {entry.snapshot_id}"
            )
        if commit_ts != entry.commit_ts.astimezone(commit_ts.tzinfo):
            raise LakeError(f"recorded cut for {catalog!r} has a different commit time")


# ============================================================================
# Private Helpers
# ============================================================================


def _file_row(row: object) -> tuple[str, int, int]:
    """Return one checked ``(path, size, row_count)`` file row."""
    if not isinstance(row, (list, tuple)) or len(row) != _FILE_ROW_FIELDS:
        raise ValueError("a file row must be (path, size, row_count)")
    path, size, count = row
    if not isinstance(path, str) or not path.strip():
        raise ValueError(f"file path must be non-empty text, not {path!r}")
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError(f"file size must be a non-negative integer, not {size!r}")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError(f"file row_count must be a non-negative integer, not {count!r}")
    return path, size, count


def _text(value: object, name: str) -> None:
    """Refuse an empty or non-text manifest field."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be non-empty text")
