"""Tests for script path helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_db.script_paths import build_ddb_script_path
from di_effect_db.script_paths import build_script_path
from di_effect_db.script_paths import build_sql_script_path

# ============================================================================
# Tests
# ============================================================================


def test_build_script_path_joins_segments():
    assert build_script_path('sql', 'orders.sql') == 'sql/orders.sql'


def test_build_sql_script_path_uses_sql_root():
    assert build_sql_script_path('orders.sql') == 'sql/orders.sql'


def test_build_ddb_script_path_uses_ddb_root():
    assert build_ddb_script_path('derive.dos') == 'ddb/derive.dos'


def test_build_script_path_requires_parts():
    with pytest.raises(ValueError):
        build_script_path('sql')


def test_build_script_path_rejects_path_separators():
    with pytest.raises(ValueError):
        build_script_path('sql', 'nested/orders.sql')
