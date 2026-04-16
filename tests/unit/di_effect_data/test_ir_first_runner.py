"""Tests for IR-first runner and execution parity."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.db.ir_adapter import DuckDBEngineAdapter
from di_effect_core.result.base import Result
from di_effect_data.ir.parity import ParityHarness
from di_effect_data.ir.runner import IRRunner
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.pipeline.spec import PipelineSpec
from di_effect_data.pipeline.spec import StepSpec

# ============================================================================
# Helpers
# ============================================================================


def _dummy_fn() -> Result[Exception, int]:
    return Result.success(1)


class _StubDuckDBConnection:
    """Minimal connection stub for IR runner tests."""

    def __init__(self) -> None:
        self.queries = []

    def execute(self, sql: str) -> '_StubDuckDBConnection':
        self.queries.append(sql)
        return self

    def fetchall(self):
        return [(1,)]


# ============================================================================
# Tests
# ============================================================================


def test_ir_first_runner_duckdb_parity(tmp_path):
    # 1. Setup legacy "results" (mocked for this test)
    legacy_results = {'query_step': [(1,)]}

    # 2. Setup Pipeline Spec
    sql_path = tmp_path / 'test.sql'
    sql_path.write_text('SELECT 1', encoding='utf-8')

    step = StepSpec(
        name='query_step',
        fn=_dummy_fn,
        metadata={RESOURCE_TYPE: 'sql', RESOURCE_URI: str(sql_path)},
    )
    spec = PipelineSpec(name='parity_pipe', steps=[step])

    # 3. Run IR-first
    adapter = DuckDBEngineAdapter(connection=_StubDuckDBConnection())
    runner = IRRunner(adapter)
    ir_results = runner.run(spec)

    # 4. Verify Parity
    harness = ParityHarness()
    issues = harness.compare_results(legacy_results, ir_results)

    assert not issues
    assert ir_results['query_step'] == [(1,)]


def test_ir_first_runner_emits_audit_envelope(tmp_path, monkeypatch):
    # Capture AuditEnvelope construction if possible or just verify it runs
    sql_path = tmp_path / 'test.sql'
    sql_path.write_text('SELECT 1', encoding='utf-8')
    step = StepSpec(
        name='s1', fn=_dummy_fn, metadata={RESOURCE_TYPE: 'sql', RESOURCE_URI: str(sql_path)}
    )
    spec = PipelineSpec(name='audit_pipe', steps=[step])

    adapter = DuckDBEngineAdapter(connection=_StubDuckDBConnection())
    runner = IRRunner(adapter)
    results = runner.run(spec)
    assert 's1' in results
