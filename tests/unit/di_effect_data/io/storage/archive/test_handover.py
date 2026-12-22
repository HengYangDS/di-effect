"""Tests for the archive lake's read-only handover check."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from hashlib import sha256
from pathlib import Path

import pytest
from attrs import evolve

import di_effect_data.io.storage.archive.handover as handover_module
from di_effect_data.io.storage.archive.handover import verify_handover
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import PART_FILE
from di_effect_data.io.storage.archive.manifest import PartitionEntry
from di_effect_data.io.storage.archive.manifest import PartitionFile
from di_effect_data.io.storage.archive.manifest import empty_manifest
from di_effect_data.io.storage.archive.manifest import manifest_bytes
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


def _listed(archive: Path) -> list[Path]:
    return sorted(archive.glob("bars/dt=*/*"))


# ============================================================================
# Tests
# ============================================================================


def test_a_clean_archive_is_retirable_and_its_files_are_unchanged(archive: Path) -> None:
    manifest_path = archive / "bars" / MANIFEST
    manifest_before = manifest_path.read_bytes()
    before = {
        path: (path.stat().st_ino, sha256(path.read_bytes()).hexdigest())
        for path in _listed(archive)
    }

    report = verify_handover(BARS, archive)

    assert report.retirable
    assert report.reconciliation.clean
    assert report.reconciliation.checked == (FIRST, SECOND)
    assert report.files_unchanged
    assert {
        path: (path.stat().st_ino, sha256(path.read_bytes()).hexdigest())
        for path in _listed(archive)
    } == before
    assert {identity.day for identity in report.files} == {FIRST, SECOND}
    assert {(identity.day, identity.path) for identity in report.files} == {
        (FIRST, PART_FILE),
        (SECOND, PART_FILE),
    }
    assert manifest_path.read_bytes() == manifest_before


def test_a_finding_keeps_the_archive_from_retiring(archive: Path) -> None:
    path = archive / "bars" / "dt=2026-01-02" / PART_FILE
    data = bytearray(path.read_bytes())
    middle = len(data) // 2
    data[middle : middle + 16] = b"\xff" * 16
    path.write_bytes(bytes(data))
    manifest_path = archive / "bars" / MANIFEST
    manifest_before = manifest_path.read_bytes()

    report = verify_handover(BARS, archive)

    assert not report.retirable
    assert not report.reconciliation.clean
    assert [finding.day for finding in report.reconciliation.findings] == [FIRST]
    assert path.read_bytes() == bytes(data)
    assert manifest_path.read_bytes() == manifest_before


def test_a_file_changed_during_the_check_is_not_retirable(
    archive: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = archive / "bars" / "dt=2026-01-05" / PART_FILE
    real = handover_module.reconcile_archive

    def corrupting(dataset: object, root: Path | str) -> object:
        report = real(dataset, root)  # type: ignore[arg-type]
        path.write_bytes(path.read_bytes() + b"\x00")
        return report

    monkeypatch.setattr(handover_module, "reconcile_archive", corrupting)

    report = verify_handover(BARS, archive)

    assert not report.files_unchanged
    assert not report.retirable


def test_a_read_only_archive_root_passes_the_handover_check(archive: Path) -> None:
    directory = archive / "bars"
    files = [path for path in archive.rglob("*") if path.is_file()]
    directories = [path for path in archive.rglob("*") if path.is_dir()]
    try:
        for file in files:
            file.chmod(0o444)
        for item in (*directories, archive):
            item.chmod(0o555)

        report = verify_handover(BARS, archive)

        assert report.retirable
        assert report.reconciliation.clean
        assert report.files_unchanged
    finally:
        for item in (archive, *directories, directory):
            item.chmod(0o755)
        for file in files:
            file.chmod(0o644)
