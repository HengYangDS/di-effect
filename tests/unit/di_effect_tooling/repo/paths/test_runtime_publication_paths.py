"""Tests for publication path resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.paths.publication import resolve_publication_paths
from di_effect_tooling.repo.paths.publication import resolve_run_directory

# ============================================================================
# Tests
# ============================================================================


def test_resolve_publication_paths_creates_archive_dir_and_builds_archive_name(
    tmp_path: Path,
) -> None:
    publication = resolve_publication_paths(
        tmp_path,
        latest_output='var/artifacts/demo/latest.json',
        archive_dir='var/artifacts/demo/archive',
        archive_stem='demo_report',
        run_id='run-001',
        index_file='var/artifacts/demo/index.jsonl',
    )

    assert publication.latest_path == (tmp_path / 'var/artifacts/demo/latest.json').resolve()
    assert publication.archive_dir == (tmp_path / 'var/artifacts/demo/archive').resolve()
    assert publication.archive_dir.is_dir()
    assert (
        publication.archive_path
        == (tmp_path / 'var/artifacts/demo/archive/demo_report.run-001.json').resolve()
    )
    assert publication.index_path == (tmp_path / 'var/artifacts/demo/index.jsonl').resolve()


def test_resolve_publication_paths_normalizes_suffix_without_leading_dot(tmp_path: Path) -> None:
    publication = resolve_publication_paths(
        tmp_path,
        latest_output='var/artifacts/demo/latest.json',
        archive_dir='var/artifacts/demo/archive',
        archive_stem='demo_report',
        run_id='run-002',
        index_file='var/artifacts/demo/index.jsonl',
        archive_suffix='json',
    )

    assert publication.archive_path.name == 'demo_report.run-002.json'


def test_resolve_run_directory_creates_one_run_scoped_directory(tmp_path: Path) -> None:
    base_dir = tmp_path / 'var' / 'artifacts' / 'archive'

    run_dir = resolve_run_directory(base_dir, 'run-003')

    assert run_dir == base_dir / 'run-003'
    assert run_dir.is_dir()
