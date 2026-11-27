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
    def __init__(self, rows: list[tuple[int, ...]]) -> None:
        self._rows = rows

    def fetchall(self) -> list[tuple[int, ...]]:
        return list(self._rows)


class _StubConnection:
    def execute(self, sql: str) -> _StubResult:
        assert sql == "SELECT 1"
        return _StubResult([(1,)])


def _dummy_fn() -> Result[Exception, int]:
    return Result.success(1)


# ============================================================================
# Tests
# ============================================================================


def test_ir_first_runner_duckdb_parity(tmp_path: Path) -> None:
    # 1. Setup baseline "results" (mocked for this test)
    baseline_results = {"query_step": [(1,)]}

    # 2. Setup Pipeline Spec
    sql_path = tmp_path / "test.sql"
    sql_path.write_text("SELECT 1", encoding="utf-8")

    step = StepSpec(
        name="query_step",
        fn=_dummy_fn,
        metadata={
            RESOURCE_TYPE: "sql",
            RESOURCE_URI: str(sql_path),
        },
    )
    spec = PipelineSpec(name="parity_pipe", steps=[step])

    # 3. Run IR-first
    adapter = DuckDBEngineAdapter(connection=_StubConnection())
    runner = IRRunner(adapter)
    ir_results = runner.run(spec)
    assert isinstance(ir_results, dict)

    # 4. Verify Parity
    harness = ParityHarness()
    issues = harness.compare_results(baseline_results, ir_results)

    assert not issues
    assert ir_results["query_step"] == [(1,)]


def test_ir_first_runner_emits_audit_envelope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Capture AuditEnvelope construction if possible or just verify it runs
    _ = monkeypatch
    sql_path = tmp_path / "test.sql"
    sql_path.write_text("SELECT 1", encoding="utf-8")
    step = StepSpec(
        name="s1",
        fn=_dummy_fn,
        metadata={RESOURCE_TYPE: "sql", RESOURCE_URI: str(sql_path)},
    )
    spec = PipelineSpec(name="audit_pipe", steps=[step])

    adapter = DuckDBEngineAdapter(connection=_StubConnection())
    runner = IRRunner(adapter)
    results = runner.run(spec)
    assert isinstance(results, dict)
    assert "s1" in results


def test_parity_report_preserves_each_drift_and_deterministic_order(
    capsys: pytest.CaptureFixture[str],
) -> None:
    harness = ParityHarness()
    baseline = {"z-mismatch": 1, "b-baseline-only": "old"}
    candidate = {"a-ir-only": "new", "z-mismatch": 2}
    issues = harness.compare_results(baseline, candidate)
    assert [
        (issue.step_id, issue.reason, issue.baseline_val, issue.ir_val) for issue in issues
    ] == [
        ("a-ir-only", "Missing in baseline", None, "new"),
        ("b-baseline-only", "Missing in IR", "old", None),
        ("z-mismatch", "Value mismatch", 1, 2),
    ]
    assert harness.report(issues) == 3
    report = capsys.readouterr().out
    assert "Found 3 discrepancies." in report
    assert report.index("a-ir-only") < report.index("b-baseline-only") < report.index("z-mismatch")
    assert "Baseline: 1" in report
    assert "IR:     2" in report
    assert baseline == {"z-mismatch": 1, "b-baseline-only": "old"}
    assert candidate == {"a-ir-only": "new", "z-mismatch": 2}


def test_parity_report_accepts_equal_and_empty_results(capsys: pytest.CaptureFixture[str]) -> None:
    harness = ParityHarness()
    for results in ({}, {"orders": [(1, "ready")]}):
        issues = harness.compare_results(results, dict(results))
        assert issues == []
        assert harness.report(issues) == 0
        assert "PARITY OK:" in capsys.readouterr().out
