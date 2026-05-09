"""Tests for SQL text loading."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_adapters.database.sql.builders.statements import build_select_literal_sql
from di_effect_adapters.database.sql.execution.loading import read_sql_file

# ============================================================================
# Tests
# ============================================================================


def test_read_sql_file_reads_contents(tmp_path: Path) -> None:
    path = tmp_path / 'query.sql'
    select_sql = build_select_literal_sql('1')
    path.write_text(select_sql, encoding='utf-8')

    assert read_sql_file(str(path)) == select_sql
