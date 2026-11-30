"""Tests for the quant daily Airflow pipeline overlay."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import examples.data_platform.quant._daily_factor_pipeline._airflow.execution as execution_module
from examples.data_platform.quant._daily_factor_pipeline._airflow.context import _AirflowStepContext
from examples.data_platform.quant._daily_factor_pipeline._airflow.pipeline import (
    _build_quant_daily_airflow_pipeline,
)
from examples.data_platform.quant._daily_factor_pipeline._pipeline.pipelines import (
    _build_quant_daily_pipeline,
)
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_build_quant_daily_airflow_pipeline_overlays_canonical_spec(tmp_path: Path) -> None:
    checkpoint_path = tmp_path / "snapshot_checkpoint.json"
    base_spec = _build_quant_daily_pipeline(
        checkpoint_path=checkpoint_path,
        trade_date="2026-01-02",
    )
    airflow_spec = _build_quant_daily_airflow_pipeline(
        checkpoint_path=checkpoint_path,
        trade_date="2026-01-02",
    )

    assert airflow_spec.name == "a_share_daily_factor"
    assert "seed_mysql_snapshot" in airflow_spec.step_names()
    assert "cleanup_xcom" in airflow_spec.step_names()
    assert "load_factor_ddb" not in airflow_spec.step_names()
    assert set(airflow_spec.step_names()) == (set(base_spec.step_names()) - {"load_factor_ddb"}) | {
        "seed_mysql_snapshot",
        "cleanup_xcom",
    }

    expected_order = tuple(
        name for name in base_spec.ordered_step_names() if name != "load_factor_ddb"
    )
    actual_order = tuple(
        name
        for name in airflow_spec.ordered_step_names()
        if name not in {"seed_mysql_snapshot", "cleanup_xcom"}
    )
    assert actual_order == expected_order

    cleanup_upstreams = {
        source for source, target in airflow_spec.edges if target == "cleanup_xcom"
    }
    assert cleanup_upstreams == {
        "load_zipper_ddb",
        "load_factor_csv",
        "load_checkpoint",
        "load_watermark",
        "load_factor_stats",
        "load_quality_snapshot",
        "load_quality_factor",
    }
    assert ("seed_mysql_snapshot", "extract_mysql_snapshot") in airflow_spec.edges
    assert airflow_spec.validate(strict=True) == []


def test_run_quant_daily_airflow_step_uses_context_bound_pipeline(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    fake_step = TestNamespace(name="compute_factor", metadata={}, inputs=())
    fake_spec = TestNamespace(step=lambda _name: fake_step, ordered_steps=lambda: (fake_step,))
    step_ctx = _AirflowStepContext(
        trade_date="2026-01-02",
        base_dir=tmp_path,
        run_id="run_demo",
        attempt=2,
    )

    def _fake_build_quant_daily_airflow_pipeline(**kwargs: object) -> object:
        calls["build_kwargs"] = dict(kwargs)
        return fake_spec

    monkeypatch.setattr(
        execution_module,
        "_build_airflow_step_context",
        lambda _context: step_ctx,
    )
    monkeypatch.setattr(
        execution_module,
        "_build_quant_daily_airflow_pipeline",
        _fake_build_quant_daily_airflow_pipeline,
    )
    monkeypatch.setattr(execution_module, "_build_dataset_producers", lambda _spec: {})
    monkeypatch.setattr(
        execution_module,
        "_run_airflow_python_step",
        lambda **kwargs: kwargs["step_ctx"].trade_date,
    )

    result = execution_module._run_quant_daily_airflow_step(step_name="compute_factor", ti=object())

    assert result == "2026-01-02"
    assert calls["build_kwargs"]["trade_date"] == "2026-01-02"
    assert calls["build_kwargs"]["checkpoint_path"] == tmp_path / "snapshot_checkpoint.json"
