"""Tests for scripts.checks.check_root_artifacts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_root_artifacts

# ============================================================================
# Tests
# ============================================================================


def test_collect_root_artifacts_flags_root_sqlite_and_placeholder_names(tmp_path: Path):
    (tmp_path / 'cache.db').write_text('', encoding='utf-8')
    (tmp_path / '${MEMORY_DB_PATH}-wal').write_text('', encoding='utf-8')
    offenders = check_root_artifacts._collect_root_artifacts(tmp_path)  # noqa: SLF001
    offender_names = sorted(path.name for path in offenders)
    assert 'cache.db' in offender_names
    assert '${MEMORY_DB_PATH}-wal' in offender_names


def test_collect_root_artifacts_ignores_nested_sqlite_files(tmp_path: Path):
    nested = tmp_path / 'var' / 'tools' / 'mcp' / 'memory'
    nested.mkdir(parents=True)
    (nested / 'memory.db').write_text('', encoding='utf-8')
    offenders = check_root_artifacts._collect_root_artifacts(tmp_path)  # noqa: SLF001
    assert offenders == []


def test_split_offenders_defers_locked_memory_placeholder(monkeypatch, tmp_path: Path):
    placeholder = tmp_path / '${MEMORY_DB_PATH}-wal'
    placeholder.write_text('', encoding='utf-8')
    sqlite = tmp_path / 'cache.db'
    sqlite.write_text('', encoding='utf-8')

    monkeypatch.setattr(
        check_root_artifacts,
        '_is_locked_memory_placeholder',
        lambda path: 'MEMORY_DB_PATH' in path.name,
    )
    hard_fail, deferred = check_root_artifacts._split_offenders([placeholder, sqlite])  # noqa: SLF001
    assert [path.name for path in deferred] == ['${MEMORY_DB_PATH}-wal']
    assert [path.name for path in hard_fail] == ['cache.db']


def test_split_offenders_cleans_transient_sitecustomize_root_pycache(tmp_path: Path):
    pycache_dir = tmp_path / '__pycache__'
    pycache_dir.mkdir()
    (pycache_dir / 'sitecustomize.cpython-312.pyc').write_bytes(b'pyc')

    hard_fail, deferred = check_root_artifacts._split_offenders([pycache_dir])  # noqa: SLF001

    assert hard_fail == []
    assert deferred == []
    assert not pycache_dir.exists()


def test_split_offenders_defers_transient_sitecustomize_root_pycache_when_cleanup_fails(
    monkeypatch,
    tmp_path: Path,
):
    pycache_dir = tmp_path / '__pycache__'
    pycache_dir.mkdir()
    (pycache_dir / 'sitecustomize.cpython-312.pyc').write_bytes(b'pyc')

    monkeypatch.setattr(
        check_root_artifacts,
        '_cleanup_transient_root_pycache',
        lambda path: False,
    )
    hard_fail, deferred = check_root_artifacts._split_offenders([pycache_dir])  # noqa: SLF001

    assert hard_fail == []
    assert deferred == [pycache_dir]


def test_split_offenders_keeps_non_transient_root_pycache_as_hard_fail(tmp_path: Path):
    pycache_dir = tmp_path / '__pycache__'
    pycache_dir.mkdir()
    (pycache_dir / 'unexpected.pyc').write_bytes(b'pyc')

    hard_fail, deferred = check_root_artifacts._split_offenders([pycache_dir])  # noqa: SLF001

    assert hard_fail == [pycache_dir]
    assert deferred == []
