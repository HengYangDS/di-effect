"""Tests for IR helpers."""

# ============================================================================
# Imports
# ============================================================================

import datetime as dt
import hashlib
from pathlib import Path

import pytest

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_core.result.base import Result
from di_effect_data.artifacts.code.hashing import compute_hash_text
from di_effect_data.ir.execution.emit import emit_pipeline_ir
from di_effect_data.ir.query.logical import build_query_logical_ir
from di_effect_data.ir.storage.cas import cas_hash
from di_effect_data.ir.storage.cas import cas_root
from di_effect_data.ir.storage.cas import write_cas_json
from di_effect_data.ir.translation.pipeline import build_pipeline_ir
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.runtime.context import RunContext
from tests._json import parse_json_document_text

# ============================================================================
# Private Helpers
# ============================================================================


def _step_a() -> Result[Exception, int]:
    """Return step a."""
    return Result.success(1)


def _step_b() -> Result[Exception, int]:
    """Return step b."""
    return Result.success(2)


# ============================================================================
# Tests
# ============================================================================


def test_build_pipeline_ir_is_deterministic() -> None:
    step_a = StepSpec(name="a", fn=_step_a, tags=("b", "a"), metadata={"b": 2, "a": 1})
    step_b = StepSpec(name="b", fn=_step_b)
    spec = PipelineSpec(name="pipe", steps=[step_b, step_a], edges=[("a", "b")])
    payload_1 = build_pipeline_ir(spec)
    payload_2 = build_pipeline_ir(spec)
    assert payload_1 == payload_2
    assert payload_1["order"] == ["a", "b"]
    assert payload_1["edges"] == [["a", "b"]]
    assert payload_1["roots"] == ["a"]
    assert [step["name"] for step in payload_1["steps"]] == ["a", "b"]


def test_build_pipeline_ir_includes_multi_root_projection() -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    step_b = StepSpec(name="b", fn=_step_b)
    step_c = StepSpec(name="c", fn=_step_b)
    spec = PipelineSpec(name="pipe", steps=[step_c, step_b, step_a], edges=[("a", "c")])

    payload = build_pipeline_ir(spec)

    assert payload["order"] == ["a", "b", "c"]
    assert payload["roots"] == ["a", "b"]


def test_cas_root_defaults_to_the_artifact_home(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DI_EFFECT_IR_CAS_ROOT", raising=False)
    assert cas_root() == Path("build/artifacts/ir-cas")


def test_write_cas_json_is_deterministic(tmp_path: Path) -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    spec = PipelineSpec(name="pipe", steps=[step_a])
    payload = build_pipeline_ir(spec)
    result_1 = write_cas_json("pipeline-ir", payload, root=str(tmp_path))
    result_2 = write_cas_json("pipeline-ir", payload, root=str(tmp_path))
    assert result_1["hash"] == result_2["hash"]
    assert result_1["path"] == result_2["path"]
    assert result_1["hash"] == cas_hash(payload)
    text = Path(result_1["path"]).read_text(encoding="utf-8")
    assert parse_json_document_text(text) == payload


def test_key_order_does_not_change_the_digest(tmp_path: Path) -> None:
    first = {
        "pipeline": {"name": "pipe", "steps": {"a": {"metadata": {"x": 1, "y": 2}}}},
        "nested": {"b": 2, "a": 1},
    }
    second = {
        "nested": {"a": 1, "b": 2},
        "pipeline": {"steps": {"a": {"metadata": {"y": 2, "x": 1}}}, "name": "pipe"},
    }

    result_1 = write_cas_json("pipeline-ir", first, root=str(tmp_path / "one"))
    result_2 = write_cas_json("pipeline-ir", second, root=str(tmp_path / "two"))
    text_1 = Path(result_1["path"]).read_text(encoding="utf-8")
    text_2 = Path(result_2["path"]).read_text(encoding="utf-8")

    assert text_1 == text_2
    assert result_1["hash"] == result_2["hash"] == cas_hash(first)
    assert cas_hash(second) == cas_hash(first)
    assert text_1.index('"a":') < text_1.index('"b":')
    assert text_1.index('"x":') < text_1.index('"y":')
    assert (
        result_1["hash"]
        == "sha256:" + hashlib.sha256(text_1.removesuffix("\n").encode("utf-8")).hexdigest()
    )
    assert parse_json_document_text(text_1) == first


def test_emit_pipeline_ir_builds_envelope(tmp_path: Path) -> None:
    step_a = StepSpec(name="a", fn=_step_a)
    spec = PipelineSpec(name="pipe", steps=[step_a])
    artifacts = emit_pipeline_ir(spec, cas_root=str(tmp_path))
    assert artifacts["envelope"]["pipeline.ir.hash"] == artifacts["cas"]["hash"]
    assert Path(artifacts["cas"]["path"]).exists()


def test_emit_pipeline_ir_binds_one_digest(tmp_path: Path) -> None:
    spec = PipelineSpec(name="pipe", steps=[StepSpec(name="a", fn=_step_a)])

    first = emit_pipeline_ir(spec, cas_root=str(tmp_path))
    second = emit_pipeline_ir(spec, cas_root=str(tmp_path))

    digest = cas_hash(build_pipeline_ir(spec))
    assert first["envelope"]["pipeline.ir.hash"] == digest
    assert second["envelope"]["pipeline.ir.hash"] == digest
    assert Path(first["cas"]["path"]).stem == digest.split(":", 1)[1]


def test_emit_pipeline_ir_envelope_holds_only_written_keys(tmp_path: Path) -> None:
    spec = PipelineSpec(name="pipe", steps=[StepSpec(name="a", fn=_step_a)])

    envelope = emit_pipeline_ir(spec, cas_root=str(tmp_path))["envelope"]

    assert set(envelope) == {"pipeline.ir.hash", "policy.profile", "policy.registry.version"}


def test_emit_pipeline_ir_takes_no_caller_keys(tmp_path: Path) -> None:
    spec = PipelineSpec(name="pipe", steps=[StepSpec(name="a", fn=_step_a)])
    extra = {"pipeline.ir.hash": "forged"}

    with pytest.raises(TypeError):
        emit_pipeline_ir(spec, cas_root=str(tmp_path), extra=extra)  # ty: ignore[unknown-argument]


def test_the_envelope_carries_the_release_and_run_identity(tmp_path: Path) -> None:
    run_context = RunContext(
        run_id="run-42",
        mode="backfill",
        as_of=dt.datetime(2026, 1, 2, tzinfo=dt.UTC),
        market="cn",
        asset_class="equity",
        frequency="1d",
        universe_id="csi300",
        calendar_id="cn-sse",
        symbology_id="isin",
    )
    spec = PipelineSpec(
        name="pipe",
        steps=[StepSpec(name="a", fn=_step_a)],
        metadata={"release.version": "2026.1"},
        run_context=run_context,
    )

    envelope = emit_pipeline_ir(spec, cas_root=str(tmp_path))["envelope"]

    assert envelope["release.version"] == "2026.1"
    assert envelope["run_id"] == "run-42"


def test_compile_pipeline_attaches_ir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("DI_EFFECT_IR_CAS_ROOT", str(tmp_path))
    step_a = StepSpec(name="a", fn=_step_a)
    spec = PipelineSpec(name="pipe", steps=[step_a])
    plan = compile_pipeline(
        spec,
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
    )
    assert plan.ir is not None
    assert sorted(plan.ir["envelope"]) == [
        "pipeline.ir.hash",
        "policy.profile",
        "policy.registry.version",
    ]


def test_build_query_logical_ir_from_sql_step(tmp_path: Path) -> None:
    sql_path = tmp_path / "query.sql"
    sql_path.write_text("select 1", encoding="utf-8")
    step_a = StepSpec(
        name="query",
        fn=_step_a,
        metadata={
            RESOURCE_TYPE: "sql",
            RESOURCE_URI: str(sql_path),
            SQL_DIALECT: "postgres",
        },
    )
    spec = PipelineSpec(name="pipe", steps=[step_a])
    payload = build_query_logical_ir(spec)
    assert payload["format"] == "sql.steps"
    assert payload["steps"][0]["resource.uri"] == str(sql_path)
    assert payload["steps"][0]["sql.dialect"] == "postgres"
    assert payload["steps"][0]["sql.text.hash"] == compute_hash_text("select 1")


def test_emit_pipeline_ir_includes_query_hash(tmp_path: Path) -> None:
    sql_path = tmp_path / "query.sql"
    sql_path.write_text("select 1", encoding="utf-8")
    step_a = StepSpec(
        name="query",
        fn=_step_a,
        metadata={RESOURCE_TYPE: "sql", RESOURCE_URI: str(sql_path)},
    )
    spec = PipelineSpec(name="pipe", steps=[step_a])
    artifacts = emit_pipeline_ir(spec, cas_root=str(tmp_path))
    assert (
        artifacts["query_logical"]["cas"]["hash"] == artifacts["envelope"]["query.ir.logical.hash"]
    )
