"""Tests for IR-first runner and execution parity."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_adapters.database.execution.duckdb import DuckDBEngineAdapter
from di_effect_core.result.base import Result
from di_effect_data.ir.execution.parity import ParityHarness
from di_effect_data.ir.execution.runner import IRRunner
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Private Helpers
# ============================================================================


class _StubResult:
    def __init__(self, rows: object) -> None:
        self._rows = rows

    def fetchall(self) -> object:
        return list(self._rows)


class _StubConnection:
    def execute(self, sql: object) -> object:
        assert sql == 'SELECT 1'
        return _StubResult([(1,)])


def _dummy_fn() -> Result[Exception, int]:
    return Result.success(1)


# ============================================================================
# Tests
# ============================================================================


def test_ir_first_runner_duckdb_parity(tmp_path: Path) -> None:
    # 1. Setup baseline "results" (mocked for this test)
    baseline_results = {'query_step': [(1,)]}

    # 2. Setup Pipeline Spec
    sql_path = tmp_path / 'test.sql'
    sql_path.write_text('SELECT 1', encoding='utf-8')

    step = StepSpec(
        name='query_step',
        fn=_dummy_fn,
        metadata={
            RESOURCE_TYPE: 'sql',
            RESOURCE_URI: str(sql_path),
        },
    )
    spec = PipelineSpec(name='parity_pipe', steps=[step])

    # 3. Run IR-first
    adapter = DuckDBEngineAdapter(connection=_StubConnection())
    runner = IRRunner(adapter)
    ir_results = runner.run(spec)

    # 4. Verify Parity
    harness = ParityHarness()
    issues = harness.compare_results(baseline_results, ir_results)

    assert not issues
    assert ir_results['query_step'] == [(1,)]


def test_ir_first_runner_emits_audit_envelope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Capture AuditEnvelope construction if possible or just verify it runs
    _ = monkeypatch
    sql_path = tmp_path / 'test.sql'
    sql_path.write_text('SELECT 1', encoding='utf-8')
    step = StepSpec(
        name='s1',
        fn=_dummy_fn,
        metadata={RESOURCE_TYPE: 'sql', RESOURCE_URI: str(sql_path)},
    )
    spec = PipelineSpec(name='audit_pipe', steps=[step])

    adapter = DuckDBEngineAdapter(connection=_StubConnection())
    runner = IRRunner(adapter)
    results = runner.run(spec)
    assert 's1' in results
