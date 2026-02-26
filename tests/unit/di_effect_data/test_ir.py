"""Tests for IR helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from di_effect_core.result.base import Result
from di_effect_data.ir.cas import write_cas_json
from di_effect_data.ir.pipeline import build_pipeline_ir
from di_effect_data.ir.runtime import emit_pipeline_ir
from di_effect_data.ir.runtime import get_ir_mode
from di_effect_data.ir.runtime import should_emit_ir
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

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
