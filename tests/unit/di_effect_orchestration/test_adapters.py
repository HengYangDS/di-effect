"""Tests for orchestration adapter contract."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.runtime.context import AdapterContext
from di_effect_orchestration.contracts.adapters import OrchestrationAdapter
from examples.dsl_and_pipelines.pipeline import build_export
from examples.dsl_and_pipelines.pipeline import build_strict_issues

# ============================================================================
# Tests
# ============================================================================


def test_adapter_context_defaults() -> None:
    ctx = AdapterContext()
    assert ctx.run_id is None
    assert ctx.task_id is None
    assert ctx.schedule_time is None
    assert ctx.attempt == 1
    assert ctx.upstream_tasks == ()


def test_example_export_shape() -> None:
    payload = build_export()
    assert payload['name'] == 'a_share_daily_etl'
    assert payload['order'] == ('extract', 'transform')
    assert payload['edges'] == (('extract', 'transform'),)
    assert payload['roots'] == ('extract',)


def test_example_strict_validation_returns_list() -> None:
    issues = build_strict_issues()
    assert isinstance(issues, list)


def test_orchestration_adapter_protocol() -> None:
    assert getattr(OrchestrationAdapter, '_is_protocol', False)
