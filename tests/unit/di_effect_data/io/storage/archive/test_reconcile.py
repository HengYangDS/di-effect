"""Tests for the archive lake's read-only reconciliation."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

import pytest
from attrs import evolve

from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import PART_FILE
from di_effect_data.io.storage.archive.manifest import ArchiveManifest
from di_effect_data.io.storage.archive.manifest import PartitionEntry
from di_effect_data.io.storage.archive.manifest import PartitionFile
from di_effect_data.io.storage.archive.manifest import empty_manifest
from di_effect_data.io.storage.archive.manifest import manifest_bytes
from di_effect_data.io.storage.archive.manifest import read_manifest
from di_effect_data.io.storage.archive.reconcile import reconcile_archive
from tests._archive import BARS
from tests._archive import hard_rows
from tests._archive import reference_digest
from tests._archive import write_with_duckdb

# ============================================================================
# Test Data
# ============================================================================

FIRST = date(2026, 1, 2)
SECOND = date(2026, 1, 5)


@pytest.fixture
def archive(tmp_path: Path) -> Path:
    """Return an archive root holding two published days of BARS, written by DuckDB."""
    home = tmp_path / "bars"
    partitions = {}
    for day in (FIRST, SECOND):
        rows = hard_rows(day)
        size = write_with_duckdb(home / f"dt={day.isoformat()}" / PART_FILE, rows)
        digest = reference_digest(BARS, rows)
        partitions[day.isoformat()] = PartitionEntry(
            rows=digest.rows,
            watermark=digest.watermark,
            checksum=digest.checksum,
            files=(PartitionFile(path=PART_FILE, size=size),),
        )
    manifest = evolve(
        empty_manifest(BARS, {"engine": "dolphindb", "version": "3.00.6"}),
        partitions=partitions,
    )
    (home / MANIFEST).write_bytes(manifest_bytes(manifest))
    return tmp_path


# ============================================================================
# Tests
# ============================================================================


def test_an_untouched_archive_is_clean(archive: Path) -> None:
    before = (archive / "bars" / MANIFEST).read_bytes()

    report = reconcile_archive(BARS, archive)

    assert report.clean
    assert report.checked == (FIRST, SECOND)
    assert (archive / "bars" / MANIFEST).read_bytes() == before


def test_a_corrupted_file_is_reported_and_left_in_place(archive: Path) -> None:
    path = archive / "bars" / "dt=2026-01-02" / PART_FILE
    data = bytearray(path.read_bytes())
    middle = len(data) // 2
    data[middle : middle + 16] = b"\xff" * 16
    path.write_bytes(bytes(data))
    manifest_path = archive / "bars" / MANIFEST
    manifest_bytes_before = manifest_path.read_bytes()
    tree_before = sorted(item.relative_to(archive) for item in archive.rglob("*"))

    report = reconcile_archive(BARS, archive)

    assert not report.clean
    assert [(finding.day, finding.kind) for finding in report.findings] in (
        [(FIRST, "unreadable")],
        [(FIRST, "mismatch")],
    )
    assert path.read_bytes() == bytes(data)
    assert manifest_path.read_bytes() == manifest_bytes_before
    assert sorted(item.relative_to(archive) for item in archive.rglob("*")) == tree_before
    assert list(_manifest(archive).partitions) == ["2026-01-02", "2026-01-05"]


def test_a_read_only_archive_root_is_reconciled(archive: Path) -> None:
    directory = archive / "bars"
    files = [path for path in archive.rglob("*") if path.is_file()]
    directories = [path for path in archive.rglob("*") if path.is_dir()]
    try:
        for file in files:
            file.chmod(0o444)
        for item in (*directories, archive):
            item.chmod(0o555)

        report = reconcile_archive(BARS, archive)

        assert report.clean
        assert report.checked == (FIRST, SECOND)
    finally:
        for item in (archive, *directories, directory):
            item.chmod(0o755)
        for file in files:
            file.chmod(0o644)


def test_a_file_whose_rows_differ_is_a_mismatch(archive: Path) -> None:
    path = archive / "bars" / "dt=2026-01-05" / PART_FILE
    size = write_with_duckdb(path, hard_rows(SECOND)[:-1])
    manifest = _manifest(archive)
    entry = manifest.partitions["2026-01-05"]
    resized = evolve(entry, files=(PartitionFile(path=PART_FILE, size=size),))
    (archive / "bars" / MANIFEST).write_bytes(
        manifest_bytes(evolve(manifest, partitions={**manifest.partitions, "2026-01-05": resized}))
    )

    report = reconcile_archive(BARS, archive)

    (finding,) = report.findings
    assert (finding.day, finding.kind) == (SECOND, "mismatch")
    assert "rows 4 found, 5 listed" in finding.detail
    assert "checksum" in finding.detail
    assert list(_manifest(archive).partitions) == ["2026-01-02", "2026-01-05"]


def test_a_file_whose_size_changed_is_a_mismatch(archive: Path) -> None:
    path = archive / "bars" / "dt=2026-01-05" / PART_FILE
    path.write_bytes(path.read_bytes() + b"\x00")

    (finding,) = reconcile_archive(BARS, archive).findings

    assert (finding.day, finding.kind) == (SECOND, "mismatch")
    assert "bytes" in finding.detail


def test_a_missing_partition_is_reported(archive: Path) -> None:
    for item in (archive / "bars" / "dt=2026-01-05").iterdir():
        item.unlink()
    (archive / "bars" / "dt=2026-01-05").rmdir()

    report = reconcile_archive(BARS, archive)

    (finding,) = report.findings
    assert (finding.day, finding.kind) == (SECOND, "missing")
    assert list(_manifest(archive).partitions) == ["2026-01-02", "2026-01-05"]
    assert reconcile_archive(BARS, archive) == report


def test_an_archive_without_a_manifest_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ArchiveError, match="no manifest under the archive root"):
        reconcile_archive(BARS, tmp_path)


# ============================================================================
# Private Helpers
# ============================================================================


def _manifest(root: Path) -> ArchiveManifest:
    """Return the archive's current manifest."""
    manifest = read_manifest(root / "bars" / MANIFEST)
    assert manifest is not None
    return manifest
