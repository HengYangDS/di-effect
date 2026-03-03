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
