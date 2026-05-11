"""Tests for IR helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_core.result.base import Result
from di_effect_data.artifacts.code.hashing import compute_hash_text
from di_effect_data.ir.execution.emit import emit_pipeline_ir
from di_effect_data.ir.query.logical import build_query_logical_ir
from di_effect_data.ir.storage.cas import write_cas_json
from di_effect_data.ir.translation.builder import translate_spec_to_ir
from di_effect_data.ir.translation.pipeline import build_pipeline_ir
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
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
    step_a = StepSpec(name='a', fn=_step_a, tags=('b', 'a'), metadata={'b': 2, 'a': 1})
    step_b = StepSpec(name='b', fn=_step_b)
    spec = PipelineSpec(name='pipe', steps=[step_b, step_a], edges=[('a', 'b')])
    payload_1 = build_pipeline_ir(spec)
    payload_2 = build_pipeline_ir(spec)
    assert payload_1 == payload_2
    assert payload_1['order'] == ['a', 'b']
    assert payload_1['edges'] == [['a', 'b']]
    assert payload_1['roots'] == ['a']
    assert [step['name'] for step in payload_1['steps']] == ['a', 'b']


def test_build_pipeline_ir_includes_multi_root_projection() -> None:
    step_a = StepSpec(name='a', fn=_step_a)
    step_b = StepSpec(name='b', fn=_step_b)
    step_c = StepSpec(name='c', fn=_step_b)
    spec = PipelineSpec(name='pipe', steps=[step_c, step_b, step_a], edges=[('a', 'c')])

    payload = build_pipeline_ir(spec)

    assert payload['order'] == ['a', 'b', 'c']
    assert payload['roots'] == ['a', 'b']


def test_translate_spec_to_ir_uses_topology_dependencies() -> None:
    step_left = StepSpec(name='left', fn=_step_a, outputs=('left_ds',))
    step_right = StepSpec(name='right', fn=_step_b, outputs=('right_ds',))
    step_join = StepSpec(name='join', fn=_step_b, inputs=('left_ds', 'right_ds'))
    spec = PipelineSpec(name='pipe', steps=[step_join, step_right, step_left])

    pipeline_ir = translate_spec_to_ir(spec)

    assert [step.id for step in pipeline_ir.steps] == ['left', 'right', 'join']
    assert pipeline_ir.steps[0].dependencies == []
    assert pipeline_ir.steps[1].dependencies == []
    assert pipeline_ir.steps[2].dependencies == ['left', 'right']


def test_write_cas_json_is_deterministic(tmp_path: Path) -> None:
    step_a = StepSpec(name='a', fn=_step_a)
    spec = PipelineSpec(name='pipe', steps=[step_a])
    payload = build_pipeline_ir(spec)
    result_1 = write_cas_json('pipeline-ir', payload, root=str(tmp_path))
    result_2 = write_cas_json('pipeline-ir', payload, root=str(tmp_path))
    assert result_1['hash'] == result_2['hash']
    assert result_1['path'] == result_2['path']
    text = Path(result_1['path']).read_text(encoding='utf-8')
    assert parse_json_document_text(text) == payload


def test_emit_pipeline_ir_builds_envelope(tmp_path: Path) -> None:
    step_a = StepSpec(name='a', fn=_step_a)
    spec = PipelineSpec(name='pipe', steps=[step_a])
    artifacts = emit_pipeline_ir(spec, cas_root=str(tmp_path))
    assert artifacts['envelope']['pipeline.ir.hash'] == artifacts['cas']['hash']
    assert 'ir.mode' not in artifacts['envelope']
    assert Path(artifacts['cas']['path']).exists()


def test_compile_pipeline_attaches_ir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv('DI_EFFECT_IR_CAS_ROOT', str(tmp_path))
    step_a = StepSpec(name='a', fn=_step_a)
    spec = PipelineSpec(name='pipe', steps=[step_a])
    plan = compile_pipeline(
        spec,
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
    )
    assert plan.ir is not None
    assert 'ir.mode' not in plan.ir['envelope']


def test_build_query_logical_ir_from_sql_step(tmp_path: Path) -> None:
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


def test_emit_pipeline_ir_includes_query_hash(tmp_path: Path) -> None:
    sql_path = tmp_path / 'query.sql'
    sql_path.write_text('select 1', encoding='utf-8')
    step_a = StepSpec(
        name='query',
        fn=_step_a,
        metadata={RESOURCE_TYPE: 'sql', RESOURCE_URI: str(sql_path)},
    )
    spec = PipelineSpec(name='pipe', steps=[step_a])
    artifacts = emit_pipeline_ir(spec, cas_root=str(tmp_path))
    assert (
        artifacts['query_logical']['cas']['hash'] == artifacts['envelope']['query.ir.logical.hash']
    )
