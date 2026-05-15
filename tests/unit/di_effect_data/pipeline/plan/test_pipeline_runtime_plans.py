"""Tests for pipeline transition runtime plan lowering."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_contracts.repo.transitions.runtime.context.profiles import build_transition_profile
from di_effect_core.result.base import Result
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.pipeline.plan.runtime_plans import build_pipeline_pack_manifest
from di_effect_data.pipeline.plan.runtime_plans import build_pipeline_runtime_plan
from di_effect_data.pipeline.plan.runtime_plans import pipeline_transition_artifacts
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Private Helpers
# ============================================================================


def _step_a() -> Result[Exception, int]:
    return Result.success(1)


# ============================================================================
# Tests
# ============================================================================


def test_pipeline_runtime_plan_uses_pipeline_ir_artifact(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('DI_EFFECT_IR_CAS_ROOT', str(tmp_path))
    spec = PipelineSpec(name='pipe', steps=[StepSpec(name='a', fn=_step_a)])
    pipeline_plan = compile_pipeline(spec)

    runtime_plan = build_pipeline_runtime_plan(
        pipeline_plan,
        mode='advise',
        profile_id='local',
        proof_set_ids=['pipeline-ir'],
    )

    assert runtime_plan.plan_id == 'plan.transition.compile.pipeline.pipe.advise'
    assert runtime_plan.mode == 'advise'
    assert runtime_plan.profile_id == 'local'
    assert runtime_plan.pack_id == 'data-pipeline'
    assert runtime_plan.proof_set_ids == ('pipeline-ir',)
    assert runtime_plan.transition_contract.to_dict()['subject_ids'] == ['pipeline.pipe']
    assert runtime_plan.transition_contract.to_dict()['contract_ids'] == ['pipeline-ir']
    assert runtime_plan.artifacts[0].kind == 'pipeline-ir'
    assert runtime_plan.artifacts[0].subject_refs == ('pipeline.pipe',)
    assert runtime_plan.artifacts[0].normalized_hash == pipeline_plan.ir['cas']['hash']
    assert Path(runtime_plan.artifacts[0].source_refs[0]).exists()


def test_pipeline_transition_artifacts_returns_empty_when_ir_missing() -> None:
    spec = PipelineSpec(name='pipe', steps=[StepSpec(name='a', fn=_step_a)])
    pipeline_plan = compile_pipeline(spec)
    object.__setattr__(pipeline_plan, 'ir', None)

    assert pipeline_transition_artifacts(pipeline_plan) == ()


def test_pipeline_runtime_plan_applies_capability_profile_and_pack_manifest(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('DI_EFFECT_IR_CAS_ROOT', str(tmp_path))
    spec = PipelineSpec(name='pipe', steps=[StepSpec(name='a', fn=_step_a)])
    pipeline_plan = compile_pipeline(spec)
    profile = build_transition_profile(
        profile_id='quant.local',
        rail='capability',
        mode='advise',
        proof_set_ids=['profile-proof'],
    )
    pack = build_pipeline_pack_manifest(
        proof_set_ids=['pack-proof'],
        evidence_sink_refs=['var/evidence/pipeline'],
    )

    runtime_plan = build_pipeline_runtime_plan(
        pipeline_plan,
        profile=profile,
        pack_manifest=pack,
    )

    assert runtime_plan.mode == 'advise'
    assert runtime_plan.profile_id == 'quant.local'
    assert runtime_plan.pack_id == 'data-pipeline'
    assert runtime_plan.proof_set_ids == ('profile-proof', 'pack-proof')
    assert runtime_plan.metadata.to_dict()['pack.rail'] == 'capability'
    assert runtime_plan.metadata.to_dict()['pack.contract_ids'] == ('pipeline-ir',)
    assert runtime_plan.metadata.to_dict()['pack.evidence_sink_refs'] == ('var/evidence/pipeline',)
