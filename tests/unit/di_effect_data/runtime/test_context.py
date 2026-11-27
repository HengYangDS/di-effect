"""Tests for di_effect_data.runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.result.base import UnwrapError
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_data.runtime.context import AdapterContext
from di_effect_data.runtime.context import unwrap_result

# ============================================================================
# Tests
# ============================================================================


def test_unwrap_result_success() -> None:
    result = Success(42)
    assert unwrap_result(result) == 42


def test_unwrap_result_failure() -> None:
    result = Failure(RuntimeError("boom"))
    with pytest.raises(UnwrapError):
        unwrap_result(result)


def test_adapter_context_normalization() -> None:
    ctx = AdapterContext(
        run_id=" run ",
        task_id="task",
        schedule_time="2026-01-31T00:00:00Z",
        attempt=2,
        upstream_tasks=(" a ", "b"),
    )
    assert ctx.run_id == "run"
    assert ctx.task_id == "task"
    assert ctx.schedule_time == "2026-01-31T00:00:00Z"
    assert ctx.attempt == 2
    assert ctx.upstream_tasks == ("a", "b")


def test_adapter_context_invalid_attempt() -> None:
    with pytest.raises(ValueError):
        AdapterContext(attempt=0)


def test_adapter_context_empty_strings_to_none() -> None:
    ctx = AdapterContext(run_id=" ", task_id=None, schedule_time=" ")
    assert ctx.run_id is None
    assert ctx.task_id is None
    assert ctx.schedule_time is None


def test_run_context_normalization_and_payload(run_context_factory: object) -> None:
    ctx = run_context_factory(
        run_id=" run ",
        market=" CN-A ",
        asset_class=" equity ",
        frequency=" 1d ",
        universe_id=" CSI300 ",
        calendar_id=" SSE ",
        symbology_id=" INTERNAL_V1 ",
        dataset_version=" v3 ",
        session_id=" CN_DAY ",
    )
    assert ctx.run_id == "run"
    assert ctx.market == "CN-A"
    assert ctx.asset_class == "equity"
    payload = ctx.to_payload()
    assert payload["as_of"] == "2024-12-31T00:00:00+00:00"


def test_run_context_rejects_invalid_mode(run_context_factory: object) -> None:
    with pytest.raises(ValueError):
        run_context_factory(mode="invalid")


def test_run_context_rejects_non_datetime_as_of(run_context_factory: object) -> None:
    with pytest.raises(TypeError):
        run_context_factory(as_of="2024-12-31")  # type: ignore[arg-type]
