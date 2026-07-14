"""Tests for direct pre-commit cache preflight behavior."""

# ============================================================================
# Imports
# ============================================================================

import sqlite3
from pathlib import Path

import pytest

import di_effect_tooling.repo.pre_commit.run as module

# ============================================================================
# Private Helpers
# ============================================================================


def _write_config(path: Path, *, additional_dependencies: bool = False) -> None:
    """Write a minimal valid config containing one remote and one local repo."""
    extra = '\n    additional_dependencies: [example-extra]' if additional_dependencies else ''
    path.write_text(
        """repos:
- repo: https://github.com/example/hooks
  rev: v1.2.3
  hooks:
  - id: example-hook"""
        + extra
        + """
- repo: local
  hooks:
  - id: local-hook
    name: local hook
    entry: echo local
    language: system
""",
        encoding='utf-8',
    )


def _write_cache_entry(cache_root: Path, *, repo: str, rev: str, path: Path) -> None:
    """Record one pre-commit repository cache row pointing to an existing path."""
    cache_root.mkdir(parents=True, exist_ok=True)
    path.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(cache_root / 'db.db') as database:
        database.execute(
            'CREATE TABLE IF NOT EXISTS repos ('
            'repo TEXT NOT NULL, ref TEXT NOT NULL, path TEXT NOT NULL, '
            'PRIMARY KEY (repo, ref))'
        )
        database.execute(
            'INSERT INTO repos (repo, ref, path) VALUES (?, ?, ?)',
            (repo, rev, str(path)),
        )


# ============================================================================
# Tests
# ============================================================================


def test_offline_cache_preflight_reports_missing_remote_repo_cache(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Remote repositories absent from the local store block offline execution."""
    config_path = tmp_path / '.pre-commit-config.yaml'
    _write_config(config_path)
    cache_root = tmp_path / 'cache'
    monkeypatch.setattr(module.Store, 'get_default_directory', lambda: str(cache_root))

    report = module.offline_cache_preflight(config_path)

    assert report['state'] == 'offline_precommit_cache_missing'
    assert report['blocking'] is True
    assert report['missing'] == [
        {
            'repo': 'https://github.com/example/hooks',
            'rev': 'v1.2.3',
            'additional_dependencies': [],
        }
    ]
    assert not cache_root.exists()


def test_offline_cache_preflight_accepts_base_and_dependency_cache_entries(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """The report is ready only when every cloned repository cache entry exists."""
    config_path = tmp_path / '.pre-commit-config.yaml'
    _write_config(config_path, additional_dependencies=True)
    cache_root = tmp_path / 'cache'
    repo = 'https://github.com/example/hooks'
    rev = 'v1.2.3'
    _write_cache_entry(
        cache_root,
        repo=module.Store.db_repo_name(repo, ()),
        rev=rev,
        path=cache_root / 'repo-base',
    )
    _write_cache_entry(
        cache_root,
        repo=module.Store.db_repo_name(repo, ('example-extra',)),
        rev=rev,
        path=cache_root / 'repo-extra',
    )
    monkeypatch.setattr(module.Store, 'get_default_directory', lambda: str(cache_root))

    report = module.offline_cache_preflight(config_path)

    assert report['state'] == 'ready'
    assert report['blocking'] is False
    assert report['missing'] == []
