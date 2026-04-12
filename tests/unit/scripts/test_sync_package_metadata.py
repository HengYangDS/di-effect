"""Tests for scripts.sync.sync_package_metadata."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.repo.package_catalog import PackageRecord
from scripts.sync import sync_package_metadata as sync
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
# ============================================================================


def _package_record(root: Path, directory_name: str, package_name: str) -> PackageRecord:
    """Return one minimal tracked package record."""
    pyproject_path = root / 'packages' / directory_name / 'pyproject.toml'
    pyproject_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        pyproject_path, '[project]\nname = "{0}"\nversion = "0.3.0"\n'.format(package_name)
    )
    return PackageRecord(
        name=package_name,
        directory=pyproject_path.parent,
        pyproject_path=pyproject_path,
        project={'name': package_name},
        data={},
    )


# ============================================================================
# Tests
# ============================================================================


def test_sync_packages_uses_canonical_package_from_policy(monkeypatch, tmp_path: Path) -> None:
    core_package = _package_record(tmp_path, 'di-effect-core', 'di-effect-core')
    compat_package = _package_record(tmp_path, 'compat-local', 'di-effect-compat')
    canonical_blocks = {
        sync.SECTION_BUILD: {'requires': ['hatchling']},
        sync.SECTION_PROJECT: {'version': ['version = "0.3.0"']},
    }
    sync_calls = []
    report_calls = []

    monkeypatch.setattr(sync, 'CANONICAL_PACKAGE', 'di-effect-core')  # noqa: SLF001
    monkeypatch.setattr(
        sync,
        'collect_package_records_or_raise',
        lambda *, root: [compat_package, core_package],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(
        sync,
        '_load_canonical_blocks',
        lambda path: canonical_blocks if path == core_package.pyproject_path else None,
    )  # noqa: SLF001
    monkeypatch.setattr(
        sync,
        '_sync_package',
        lambda path, *, canonical_blocks, check: (
            sync_calls.append((path, canonical_blocks, check))
            or (path == compat_package.pyproject_path)
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(
        sync,
        '_report_sync',
        lambda touched, root, check: report_calls.append((touched, root, check)) or 0,
    )  # noqa: SLF001

    exit_code = sync._sync_packages(tmp_path, check=True)  # noqa: SLF001

    assert exit_code == 0
    assert sync_calls == [
        (compat_package.pyproject_path, canonical_blocks, True),
    ]
    assert report_calls == [
        ([compat_package.pyproject_path], tmp_path, True),
    ]


def test_sync_packages_fails_when_canonical_package_is_missing(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(sync, 'CANONICAL_PACKAGE', 'di-effect-core')  # noqa: SLF001
    monkeypatch.setattr(sync, 'collect_package_records_or_raise', lambda *, root: [])  # noqa: ARG005,SLF001

    with pytest.raises(SystemExit, match=r"Canonical package 'di-effect-core' not found\."):
        sync._sync_packages(tmp_path, check=False)  # noqa: SLF001
