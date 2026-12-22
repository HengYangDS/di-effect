"""Tests that the archive lake package is frozen: it declares, reads, reconciles and verifies a
handover only."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import importlib.util
import pkgutil

import di_effect_data.io.storage.archive as archive_package

# ============================================================================
# Test Data
# ============================================================================

# Every module of the archive package, with the public functions and classes each defines itself.
_SURFACE = {
    "dataset": {
        "ArchiveColumn",
        "ArchiveDataset",
        "ArchiveError",
        "ColumnKind",
        "PartitionDigest",
        "TimestampUnit",
    },
    "encoding": {"duckdb_digest", "duckdb_row_sql", "duckdb_value_sql"},
    "handover": {"ArchiveFileIdentity", "ArchiveHandover", "verify_handover"},
    "layout": {"partition_name"},
    "manifest": {
        "ArchiveManifest",
        "PartitionEntry",
        "PartitionFile",
        "canonical_section",
        "check_manifest",
        "empty_manifest",
        "entry_record",
        "manifest_bytes",
        "read_manifest",
    },
    "reconcile": {
        "ArchiveFinding",
        "ArchiveReconciliation",
        "FindingKind",
        "partition_finding",
        "reconcile_archive",
        "reconcile_manifest",
    },
}
_FORBIDDEN_NAMES = {"export_archive", "write_manifest", "hold_dataset"}


# ============================================================================
# Tests
# ============================================================================


def test_the_archive_package_exposes_no_writer() -> None:
    assert archive_package.__name__ == "di_effect_data.io.storage.archive"
    modules = {info.name for info in pkgutil.iter_modules(archive_package.__path__) if info.name}
    assert modules == set(_SURFACE)
    for name, expected in _SURFACE.items():
        module = importlib.import_module(f"{archive_package.__name__}.{name}")
        defined = {
            member
            for member, value in vars(module).items()
            if not member.startswith("_") and getattr(value, "__module__", None) == module.__name__
        }
        assert defined == expected, name
        assert not defined & _FORBIDDEN_NAMES, name
    assert (
        importlib.util.find_spec("di_effect_data.io.connectors.database.dolphindb.archive") is None
    )
