"""Tests for compiled orchestration transition runtime plan lowering."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_contracts.repo.transitions.runtime.context.profiles import build_transition_profile
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.compiled.runtime_plans import build_orchestration_pack_manifest
from di_effect_orchestration.runtime.compiled.runtime_plans import build_orchestration_runtime_plan
from di_effect_orchestration.runtime.compiled.runtime_plans import (
    orchestration_transition_artifacts,
)

# ============================================================================
# Private Helpers
# ============================================================================


@step(outputs=('ds://orders/raw',))
def extract_orders() -> int:
    return 1


@step(inputs=('ds://orders/raw',), outputs=('ds://orders/curated',))
def load_orders(_value: int) -> int:
    return 2


def _orders_pipeline_spec() -> PipelineSpec:
    return (
        pipeline('orders_assets')
        .metadata(
            {
                'dataset.id': 'ds://orders/curated',
                'release.version': '2026.1',
            }
        )
        .steps(extract_orders, load_orders)
        .build()
    )


# ============================================================================
# Tests
# ============================================================================


def test_orchestration_runtime_plan_uses_compiled_source_artifact(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('DI_EFFECT_IR_CAS_ROOT', str(tmp_path))
    spec = _orders_pipeline_spec()
    source = compile_orchestration_source(spec, None, strict=True, profile='base')

    runtime_plan = build_orchestration_runtime_plan(
        source,
        mode='advise',
        profile_id='local',
        proof_set_ids=['orchestration-ir'],
    )

    assert runtime_plan.plan_id == 'plan.transition.compile.orchestration.orders_assets.advise'
    assert runtime_plan.mode == 'advise'
    assert runtime_plan.profile_id == 'local'
    assert runtime_plan.pack_id == 'orchestration-compiled-source'
    assert runtime_plan.proof_set_ids == ('orchestration-ir',)
    assert runtime_plan.transition_contract.to_dict()['subject_ids'] == [
        'orchestration.orders_assets'
    ]
    assert runtime_plan.artifacts[0].kind == 'compiled-orchestration-source'
    assert runtime_plan.artifacts[0].subject_refs == ('orchestration.orders_assets',)
    assert runtime_plan.artifacts[0].normalized_hash == source.plan.ir['cas']['hash']
    assert Path(runtime_plan.artifacts[0].source_refs[0]).exists()


def test_orchestration_runtime_plan_applies_capability_profile_and_pack_manifest(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('DI_EFFECT_IR_CAS_ROOT', str(tmp_path))
    spec = _orders_pipeline_spec()
    source = compile_orchestration_source(spec, None, strict=True, profile='base')
    profile = build_transition_profile(
        profile_id='orchestration.local',
        rail='capability',
        mode='advise',
        proof_set_ids=['profile-proof'],
    )
    pack = build_orchestration_pack_manifest(
        proof_set_ids=['pack-proof'],
        evidence_sink_refs=['var/evidence/orchestration'],
    )

    runtime_plan = build_orchestration_runtime_plan(
        source,
        profile=profile,
        pack_manifest=pack,
    )

    assert runtime_plan.mode == 'advise'
    assert runtime_plan.profile_id == 'orchestration.local'
    assert runtime_plan.pack_id == 'orchestration-compiled-source'
    assert runtime_plan.proof_set_ids == ('profile-proof', 'pack-proof')
    assert runtime_plan.metadata.to_dict()['pack.rail'] == 'capability'
    assert runtime_plan.metadata.to_dict()['pack.contract_ids'] == (
        'compiled-orchestration-source',
    )
    assert runtime_plan.metadata.to_dict()['pack.evidence_sink_refs'] == (
        'var/evidence/orchestration',
    )


def test_orchestration_transition_artifacts_returns_empty_when_ir_missing() -> None:
    spec = _orders_pipeline_spec()
    source = compile_orchestration_source(spec, None, strict=True, profile='base')
    object.__setattr__(source.plan, 'ir', None)

    assert orchestration_transition_artifacts(source) == ()
