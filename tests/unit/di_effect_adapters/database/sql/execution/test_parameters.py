"""Tests for SQL runtime parameter assembly."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime

import pytest

from di_effect_adapters.database.sql.execution.parameters import build_sql_params
from di_effect_adapters.database.sql.keys import SQL_PARAMS

# ============================================================================
# Tests
# ============================================================================


def test_build_sql_params_merges_runtime_ds() -> None:
    runtime_ctx = {'schedule_time': datetime(2026, 2, 1, 9, 0, 0)}
    params = build_sql_params({SQL_PARAMS: {'foo': 1}}, runtime_ctx)

    assert params == {'foo': 1, 'ds': '2026-02-01'}


def test_build_sql_params_accepts_date() -> None:
    runtime_ctx = {'schedule_time': date(2026, 2, 4)}
    params = build_sql_params({}, runtime_ctx)

    assert params == {'ds': '2026-02-04'}


def test_build_sql_params_ignores_none_schedule_time() -> None:
    assert build_sql_params({}, {'schedule_time': None}) == {}


def test_build_sql_params_uses_string_schedule_time() -> None:
    runtime_ctx = {'schedule_time': '2026-02-02T00:00:00Z'}
    params = build_sql_params({}, runtime_ctx)

    assert params == {'ds': '2026-02-02'}


def test_build_sql_params_keeps_existing_ds() -> None:
    runtime_ctx = {'schedule_time': datetime(2026, 2, 3, 0, 0, 0)}
    params = build_sql_params({SQL_PARAMS: {'ds': '2026-01-01'}}, runtime_ctx)

    assert params == {'ds': '2026-01-01'}


def test_build_sql_params_ignores_empty_schedule_time() -> None:
    assert build_sql_params({}, {'schedule_time': ''}) == {}


def test_build_sql_params_rejects_non_mapping() -> None:
    with pytest.raises(TypeError):
        build_sql_params({SQL_PARAMS: ['bad']})
