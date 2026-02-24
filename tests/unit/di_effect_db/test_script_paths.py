"""Tests for script path helpers."""

# ============================================================================
# Imports
# ============================================================================

import posixpath

import pytest

from di_effect_db.script_paths import DDB_SCRIPT_DIR
from di_effect_db.script_paths import SQL_SCRIPT_DIR
from di_effect_db.script_paths import build_ddb_script_path
from di_effect_db.script_paths import build_script_path
from di_effect_db.script_paths import build_sql_script_path

# ============================================================================
# Tests
# ============================================================================


def test_build_script_path_joins_segments():
    expected = posixpath.join(SQL_SCRIPT_DIR, 'orders.sql')
    assert build_script_path(SQL_SCRIPT_DIR, 'orders.sql') == expected


def test_build_sql_script_path_uses_sql_root():
    expected = posixpath.join(SQL_SCRIPT_DIR, 'orders.sql')
    assert build_sql_script_path('orders.sql') == expected


def test_build_ddb_script_path_uses_ddb_root():
    expected = posixpath.join(DDB_SCRIPT_DIR, 'derive.dos')
    assert build_ddb_script_path('derive.dos') == expected


def test_build_script_path_requires_parts():
    with pytest.raises(ValueError):
        build_script_path(SQL_SCRIPT_DIR)


def test_build_script_path_rejects_path_separators():
    with pytest.raises(ValueError):
        build_script_path(SQL_SCRIPT_DIR, 'nested/orders.sql')
