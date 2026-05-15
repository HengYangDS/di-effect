"""Tests for orchestration projection-bundle transition runtime lowering."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

import pytest

from di_effect_contracts.repo.transitions.runtime.context.profiles import build_transition_profile
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_orchestration.contracts.adapters import AdapterManifest
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.projection_bundle import build_projection_bundle
from di_effect_orchestration.runtime.projections.runtime_plans import (
    build_projection_bundle_pack_manifest,
)
from di_effect_orchestration.runtime.projections.runtime_plans import (
    build_projection_bundle_runtime_plan,
)
from di_effect_orchestration.runtime.projections.runtime_plans import (
    projection_bundle_transition_artifacts,
)

# ============================================================================
# Fakes
# ============================================================================


class FakeProjectionAdapter:
    """Projection adapter for tests."""

    def manifest(self) -> AdapterManifest:
        """Return adapter manifest metadata."""
        return AdapterManifest(name='fake', adapter_type='orchestration')

    def export(self, source: object, *, export_format: Optional[str] = None) -> object:
        """Project one compiled source."""
        return {'name': source.plan.name, 'format': export_format or 'payload'}


# ============================================================================
# Private Helpers
# ============================================================================


@step(outputs=('ds://orders/raw',))
def extract_orders() -> int:
    return 1


@step(inputs=('ds://orders/raw',), outputs=('ds://orders/curated',))
def load_orders(_value: int) -> int:
    return 2


def _projection_bundle() -> object:
    spec = (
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
    source = compile_orchestration_source(spec, None, strict=True, profile='base')
    return build_projection_bundle(
        source,
        adapters={'fake': FakeProjectionAdapter()},
        export_formats={'fake': 'payload'},
    )


# ============================================================================
# Tests
# ============================================================================


def test_projection_bundle_runtime_plan_uses_projection_artifact(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('DI_EFFECT_IR_CAS_ROOT', str(tmp_path))
    bundle = _projection_bundle()

    runtime_plan = build_projection_bundle_runtime_plan(
        bundle,
        mode='advise',
        profile_id='local',
        proof_set_ids=['projection'],
    )

    assert (
        runtime_plan.plan_id
        == 'plan.transition.project.orchestration-projection.orders_assets.advise'
    )
    assert runtime_plan.mode == 'advise'
    assert runtime_plan.profile_id == 'local'
    assert runtime_plan.pack_id == 'orchestration-projection'
    assert runtime_plan.proof_set_ids == ('projection',)
    assert runtime_plan.transition_contract.to_dict()['subject_ids'] == [
        'orchestration-projection.orders_assets'
    ]
    assert runtime_plan.artifacts[0].kind == 'orchestration-projection-bundle'
    assert runtime_plan.artifacts[0].projection_refs == ('fake',)
    assert Path(runtime_plan.artifacts[0].source_refs[0]).exists()


def test_projection_bundle_runtime_plan_applies_profile_and_pack_manifest(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('DI_EFFECT_IR_CAS_ROOT', str(tmp_path))
    bundle = _projection_bundle()
    profile = build_transition_profile(
        profile_id='projection.local',
        rail='capability',
        mode='advise',
        proof_set_ids=['profile-proof'],
    )
    pack = build_projection_bundle_pack_manifest(
        proof_set_ids=['pack-proof'],
        evidence_sink_refs=['var/evidence/projection'],
    )

    runtime_plan = build_projection_bundle_runtime_plan(
        bundle,
        profile=profile,
        pack_manifest=pack,
    )

    assert runtime_plan.mode == 'advise'
    assert runtime_plan.profile_id == 'projection.local'
    assert runtime_plan.pack_id == 'orchestration-projection'
    assert runtime_plan.proof_set_ids == ('profile-proof', 'pack-proof')
    assert runtime_plan.metadata.to_dict()['pack.rail'] == 'capability'
    assert runtime_plan.metadata.to_dict()['pack.contract_ids'] == (
        'orchestration-projection-bundle',
    )
    assert runtime_plan.metadata.to_dict()['pack.evidence_sink_refs'] == (
        'var/evidence/projection',
    )


def test_projection_bundle_transition_artifacts_returns_empty_when_ir_missing() -> None:
    bundle = _projection_bundle()
    object.__setattr__(bundle.source.plan, 'ir', None)

    assert projection_bundle_transition_artifacts(bundle) == ()
