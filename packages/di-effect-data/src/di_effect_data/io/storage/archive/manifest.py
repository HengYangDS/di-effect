"""Archive-lake manifest.

Responsibility: Own the manifest record of one archived dataset, its byte-stable serialisation, and
its atomic replacement.
Usage: The export and the reconciliation read and replace it; a reader trusts a partition only when
the manifest lists it.
Boundary: No partition files and no digest computation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import tempfile
from collections.abc import Mapping
from pathlib import Path

from attrs import frozen

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.dataset import PartitionDigest
from di_effect_data.io.storage.archive.encoding import ENCODING_VERSION
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class PartitionFile:
    """One file of a published partition, relative to the partition's directory."""

    path: str
    size: int


@frozen
class PartitionEntry:
    """What the manifest records for one published partition."""

    rows: int
    watermark: str
    checksum: str
    files: tuple[PartitionFile, ...]

    def digest(self) -> PartitionDigest:
        """Return the digest the source reported when the partition was published."""
        return PartitionDigest(rows=self.rows, watermark=self.watermark, checksum=self.checksum)


@frozen
class ArchiveManifest:
    """The manifest of one archived dataset.

    Attributes:
        dataset: The dataset's name.
        partition_column: The column the Hive paths carry.
        canonical: The encoding, columns, order and watermark the checksums were computed with.
        source: The engine and version that reported the digests.
        partitions: The published partitions, by ISO date.
    """

    dataset: str
    partition_column: str
    canonical: Mapping[str, object]
    source: Mapping[str, str]
    partitions: Mapping[str, PartitionEntry]


# ============================================================================
# Public API
# ============================================================================


def canonical_section(dataset: ArchiveDataset) -> dict[str, object]:
    """Return the manifest's canonical section for a declaration."""
    return {
        "columns": [column.canonical() for column in dataset.columns],
        "encoding": ENCODING_VERSION,
        "order": list(dataset.order),
        "watermark": dataset.watermark,
    }


def empty_manifest(dataset: ArchiveDataset, source: Mapping[str, str]) -> ArchiveManifest:
    """Return the manifest of a dataset that has no published partition yet."""
    return ArchiveManifest(
        dataset=dataset.name,
        partition_column=dataset.partition_column,
        canonical=canonical_section(dataset),
        source=dict(source),
        partitions={},
    )


def check_manifest(manifest: ArchiveManifest, dataset: ArchiveDataset) -> None:
    """Refuse a manifest that was written for another declaration.

    Raises:
        ArchiveError: The dataset, the partition column or the canonical section differ.
    """
    expected = (dataset.name, dataset.partition_column, canonical_section(dataset))
    found = (manifest.dataset, manifest.partition_column, dict(manifest.canonical))
    if found != expected:
        raise ArchiveError(
            f"the manifest of {dataset.name!r} was written for another declaration; a changed"
            " declaration is a new dataset"
        )


def manifest_bytes(manifest: ArchiveManifest) -> bytes:
    """Serialise a manifest; the same content always gives the same bytes."""
    document = {
        "canonical": dict(manifest.canonical),
        "dataset": manifest.dataset,
        "partition_column": manifest.partition_column,
        "partitions": {key: entry_record(entry) for key, entry in manifest.partitions.items()},
        "source": dict(manifest.source),
    }
    return (dump_json_mapping(document, sort_keys=True) + "\n").encode()


def entry_record(entry: PartitionEntry) -> dict[str, object]:
    """Return a partition entry as the manifest records it."""
    return {
        "checksum": entry.checksum,
        "files": [{"bytes": item.size, "path": item.path} for item in entry.files],
        "rows": entry.rows,
        "watermark": entry.watermark,
    }


def read_manifest(path: Path) -> ArchiveManifest | None:
    """Read a manifest, or return ``None`` when the file does not exist.

    Raises:
        ArchiveError: The file exists but is not a manifest.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    try:
        return _parsed(parse_json_mapping(text))
    except (ValueError, TypeError, KeyError) as exc:
        raise ArchiveError(f"{path.name} is not a readable manifest: {exc}") from None


def write_manifest(path: Path, manifest: ArchiveManifest) -> None:
    """Replace a manifest atomically: a reader sees the old one or the new one, never a part."""
    handle, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(manifest_bytes(manifest))
            stream.flush()
            os.fsync(stream.fileno())
        Path(temporary).replace(path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


# ============================================================================
# Private Helpers
# ============================================================================


def _parsed(document: Mapping[str, DynamicValue]) -> ArchiveManifest:
    """Return the manifest a parsed JSON document holds."""
    partitions = {
        str(key): PartitionEntry(
            rows=_integer(entry["rows"]),
            watermark=str(entry["watermark"]),
            checksum=str(entry["checksum"]),
            files=tuple(
                PartitionFile(path=str(item["path"]), size=_integer(item["bytes"]))
                for item in entry["files"]
            ),
        )
        for key, entry in dict(document["partitions"]).items()
    }
    return ArchiveManifest(
        dataset=str(document["dataset"]),
        partition_column=str(document["partition_column"]),
        canonical=dict(document["canonical"]),
        source={str(key): str(value) for key, value in dict(document["source"]).items()},
        partitions=partitions,
    )


def _integer(value: object) -> int:
    """Return a JSON integer, refusing a boolean or a float."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{value!r} is not an integer")
    return value
