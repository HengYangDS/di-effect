"""Tests for IR helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from di_effect_core.result.base import Result
from di_effect_data.ir.cas import write_cas_json
from di_effect_data.ir.pipeline import build_pipeline_ir
from di_effect_data.ir.query import build_query_logical_ir
from di_effect_data.ir.runtime import emit_pipeline_ir
from di_effect_data.ir.runtime import get_ir_mode
from di_effect_data.ir.runtime import should_emit_ir
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.plan import compile_pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.script_registry import compute_hash_text

# ============================================================================
# Helpers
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


def test_build_pipeline_ir_is_deterministic():
    step_a = StepSpec(name='a', fn=_step_a, tags=('b', 'a'), metadata={'b': 2, 'a': 1})
    step_b = StepSpec(name='b', fn=_step_b)
    spec = PipelineSpec(name='pipe', steps=[step_b, step_a], edges=[('a', 'b')])
    payload_1 = build_pipeline_ir(spec)
    payload_2 = build_pipeline_ir(spec)
    assert payload_1 == payload_2
    assert payload_1['order'] == ['a', 'b']
    assert payload_1['edges'] == [['a', 'b']]


def test_write_cas_json_is_deterministic(tmp_path):
    step_a = StepSpec(name='a', fn=_step_a)
    spec = PipelineSpec(name='pipe', steps=[step_a])
    payload = build_pipeline_ir(spec)
    result_1 = write_cas_json('pipeline-ir', payload, root=str(tmp_path))
    result_2 = write_cas_json('pipeline-ir', payload, root=str(tmp_path))
    assert result_1['hash'] == result_2['hash']
    assert result_1['path'] == result_2['path']
    text = Path(result_1['path']).read_text(encoding='utf-8')
    assert json.loads(text) == payload


def test_ir_mode_normalization(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_IR_MODE', 'shadow')
    assert get_ir_mode() == 'shadow'
    assert should_emit_ir() is True

    monkeypatch.setenv('DI_EFFECT_IR_MODE', 'IR-FIRST')
    assert get_ir_mode() == 'ir_first'
    assert should_emit_ir() is True

    monkeypatch.setenv('DI_EFFECT_IR_MODE', 'nope')
    assert get_ir_mode() == 'legacy'
    assert should_emit_ir() is False


def test_emit_pipeline_ir_builds_envelope(tmp_path):
    step_a = StepSpec(name='a', fn=_step_a)
    spec = PipelineSpec(name='pipe', steps=[step_a])
    artifacts = emit_pipeline_ir(spec, ir_mode='shadow', cas_root=str(tmp_path))
    assert artifacts['envelope']['pipeline.ir.hash'] == artifacts['cas']['hash']
    assert artifacts['envelope']['ir.mode'] == 'shadow'
    assert Path(artifacts['cas']['path']).exists()


def test_compile_pipeline_attaches_ir(monkeypatch, tmp_path):
    monkeypatch.setenv('DI_EFFECT_IR_MODE', 'shadow')
    monkeypatch.setenv('DI_EFFECT_IR_CAS_ROOT', str(tmp_path))
    step_a = StepSpec(name='a', fn=_step_a)
    spec = PipelineSpec(name='pipe', steps=[step_a])
    plan = compile_pipeline(
        spec,
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
    )
    assert plan.ir is not None
    assert plan.ir['envelope']['ir.mode'] == 'shadow'


def test_build_query_logical_ir_from_sql_step(tmp_path):
    sql_path = tmp_path / 'query.sql'
    sql_path.write_text('select 1', encoding='utf-8')
    step_a = StepSpec(
        name='query',
        fn=_step_a,
        metadata={
            RESOURCE_TYPE: 'sql',
            RESOURCE_URI: str(sql_path),
            SQL_DIALECT: 'postgres',
        },
    )
    spec = PipelineSpec(name='pipe', steps=[step_a])
    payload = build_query_logical_ir(spec)
    assert payload['format'] == 'substrait.logical.placeholder'
    assert payload['steps'][0]['resource.uri'] == str(sql_path)
    assert payload['steps'][0]['sql.dialect'] == 'postgres'
    assert payload['steps'][0]['sql.text.hash'] == compute_hash_text('select 1')


def test_emit_pipeline_ir_includes_query_hash(tmp_path):
    sql_path = tmp_path / 'query.sql'
    sql_path.write_text('select 1', encoding='utf-8')
    step_a = StepSpec(
        name='query',
        fn=_step_a,
        metadata={RESOURCE_TYPE: 'sql', RESOURCE_URI: str(sql_path)},
    )
    spec = PipelineSpec(name='pipe', steps=[step_a])
    artifacts = emit_pipeline_ir(spec, ir_mode='shadow', cas_root=str(tmp_path))
    assert (
        artifacts['query_logical']['cas']['hash'] == artifacts['envelope']['query.ir.logical.hash']
    )
