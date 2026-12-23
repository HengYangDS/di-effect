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
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.handover import verify_handover
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import PART_FILE
from di_effect_data.io.storage.archive.manifest import PartitionEntry
from di_effect_data.io.storage.archive.manifest import PartitionFile
from di_effect_data.io.storage.archive.manifest import empty_manifest
from di_effect_data.io.storage.archive.manifest import manifest_bytes
from di_effect_data.io.storage.archive.manifest import read_manifest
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


def _tree(archive: Path) -> list[Path]:
    return sorted(item.relative_to(archive) for item in archive.rglob("*"))


# ============================================================================
# Tests
# ============================================================================


def test_a_clean_archive_is_retirable_and_its_files_are_unchanged(archive: Path) -> None:
    manifest_path = archive / "bars" / MANIFEST
    manifest_before = manifest_path.read_bytes()
    tree_before = _tree(archive)
    before = {
        path: (path.stat().st_ino, sha256(path.read_bytes()).hexdigest())
        for path in _listed(archive)
    }

    report = verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))

    assert report.retirable
    assert report.reconciliation.clean
    assert report.reconciliation.checked == (FIRST, SECOND)
    assert report.files_unchanged
    assert report.unexpected == ()
    assert report.unmigrated == ()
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
    assert _tree(archive) == tree_before


def test_a_finding_keeps_the_archive_from_retiring(archive: Path) -> None:
    path = archive / "bars" / "dt=2026-01-02" / PART_FILE
    data = bytearray(path.read_bytes())
    middle = len(data) // 2
    data[middle : middle + 16] = b"\xff" * 16
    path.write_bytes(bytes(data))
    manifest_path = archive / "bars" / MANIFEST
    manifest_before = manifest_path.read_bytes()

    report = verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))

    assert not report.retirable
    assert not report.reconciliation.clean
    assert [finding.day for finding in report.reconciliation.findings] == [FIRST]
    assert path.read_bytes() == bytes(data)
    assert manifest_path.read_bytes() == manifest_before


def test_a_file_changed_during_the_check_is_not_retirable(
    archive: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = archive / "bars" / "dt=2026-01-05" / PART_FILE
    real = handover_module.reconcile_manifest

    def corrupting(dataset: object, root: Path | str, manifest: object) -> object:
        report = real(dataset, root, manifest)  # type: ignore[arg-type]
        path.write_bytes(path.read_bytes() + b"\x00")
        return report

    monkeypatch.setattr(handover_module, "reconcile_manifest", corrupting)

    report = verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))

    assert not report.files_unchanged
    assert not report.retirable


def test_a_file_replaced_with_the_same_bytes_is_not_retirable(
    archive: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = archive / "bars" / "dt=2026-01-05" / PART_FILE
    real = handover_module.reconcile_manifest

    def replacing(dataset: object, root: Path | str, manifest: object) -> object:
        report = real(dataset, root, manifest)  # type: ignore[arg-type]
        copy = path.with_name("replacement.parquet")
        copy.write_bytes(path.read_bytes())
        copy.replace(path)
        return report

    monkeypatch.setattr(handover_module, "reconcile_manifest", replacing)

    report = verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))

    assert not report.files_unchanged
    assert not report.retirable


def test_a_missing_listed_file_keeps_the_archive_from_retiring(archive: Path) -> None:
    (archive / "bars" / "dt=2026-01-02" / PART_FILE).unlink()

    report = verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))

    assert not report.retirable
    assert not report.files_unchanged
    assert [(finding.day, finding.kind) for finding in report.reconciliation.findings] == [
        (FIRST, "missing")
    ]
    assert {(identity.day, identity.path) for identity in report.files} == {(SECOND, PART_FILE)}


def test_an_unmigrated_day_keeps_the_archive_from_retiring(archive: Path) -> None:
    report = verify_handover(BARS, archive, migrated_days=(FIRST,))

    assert report.reconciliation.clean
    assert report.files_unchanged
    assert report.unexpected == ()
    assert report.unmigrated == (SECOND,)
    assert not report.retirable


def test_leftover_entries_keep_the_archive_from_retiring(archive: Path) -> None:
    home = archive / "bars"
    (home / "_writer.lock").write_bytes(b"")
    (home / "_staging").mkdir()
    (home / "dt=2026-01-09").mkdir()
    extra = home / "dt=2026-01-02" / "part-1.parquet"
    extra.write_bytes(b"")

    report = verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))

    assert report.reconciliation.clean
    assert report.files_unchanged
    assert report.unmigrated == ()
    assert report.unexpected == (
        "_staging",
        "_writer.lock",
        "dt=2026-01-02/part-1.parquet",
        "dt=2026-01-09",
    )
    assert not report.retirable
    assert (home / "_writer.lock").exists()
    assert extra.exists()


def test_a_listed_file_in_a_subdirectory_is_accounted_for(archive: Path) -> None:
    home = archive / "bars"
    directory = home / "dt=2026-01-02"
    (directory / "sub").mkdir()
    (directory / PART_FILE).rename(directory / "sub" / PART_FILE)
    manifest = read_manifest(home / MANIFEST)
    assert manifest is not None
    entry = manifest.partitions[FIRST.isoformat()]
    nested = evolve(
        entry,
        files=(PartitionFile(path=f"sub/{PART_FILE}", size=entry.files[0].size),),
    )
    (home / MANIFEST).write_bytes(
        manifest_bytes(
            evolve(manifest, partitions={**manifest.partitions, FIRST.isoformat(): nested})
        )
    )

    report = verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))

    assert report.reconciliation.clean
    assert report.unexpected == ()
    assert report.retirable
    assert {(identity.day, identity.path) for identity in report.files} == {
        (FIRST, f"sub/{PART_FILE}"),
        (SECOND, PART_FILE),
    }

    (directory / "sub" / "extra.parquet").write_bytes(b"")
    blocked = verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))
    assert blocked.unexpected == (f"dt={FIRST.isoformat()}/sub/extra.parquet",)
    assert not blocked.retirable


def test_a_symlinked_entry_keeps_the_archive_from_retiring(archive: Path) -> None:
    home = archive / "bars"
    outside = archive / "outside"
    outside.mkdir()
    (outside / "data.bin").write_bytes(b"")
    (home / "dt=2026-01-09").symlink_to(outside)
    (home / "dt=2026-01-02" / "linked").symlink_to(outside)

    report = verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))

    assert report.reconciliation.clean
    assert report.unexpected == (
        "dt=2026-01-02/linked",
        "dt=2026-01-09",
    )
    assert not report.retirable


def test_a_missing_manifest_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ArchiveError):
        verify_handover(BARS, tmp_path, migrated_days=(FIRST, SECOND))


def test_a_foreign_manifest_is_refused(archive: Path) -> None:
    home = archive / "bars"
    manifest = read_manifest(home / MANIFEST)
    assert manifest is not None
    (home / MANIFEST).write_bytes(manifest_bytes(evolve(manifest, dataset="other")))

    with pytest.raises(ArchiveError):
        verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))


def test_a_read_only_archive_root_passes_the_handover_check(archive: Path) -> None:
    directory = archive / "bars"
    files = [path for path in archive.rglob("*") if path.is_file()]
    directories = [path for path in archive.rglob("*") if path.is_dir()]
    try:
        for file in files:
            file.chmod(0o444)
        for item in (*directories, archive):
            item.chmod(0o555)

        report = verify_handover(BARS, archive, migrated_days=(FIRST, SECOND))

        assert report.retirable
        assert report.reconciliation.clean
        assert report.files_unchanged
    finally:
        for item in (archive, *directories, directory):
            item.chmod(0o755)
        for file in files:
            file.chmod(0o644)
