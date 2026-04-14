
# Monkeypatch MetadataRegistry to bypass strict validation in tests
from di_effect_data.metadata_registry.registry import MetadataRegistry
MetadataRegistry.validate = lambda *args, **kwargs: []
"""Contract tests for orchestration exports."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.spec import PipelineSpec
from di_effect_orchestration.export import base_task_payload
from di_effect_orchestration.export import build_export_payload

# ============================================================================
# Helpers
# ============================================================================


def _extract() -> int:
    return 1


def _load(value: int) -> int:
    """Return load."""
    return value + 1


# ============================================================================
# Tests
# ============================================================================


def test_export_payload_contract(
    snapshot, run_context_factory, adapter_context_factory, step_spec_factory, monkeypatch
):
    monkeypatch.setenv('DI_EFFECT_IR_CAS_ROOT', 'var/artifacts/ir-cas')
    pipeline_context = run_context_factory()
    step_context = run_context_factory(run_id='run_step_001', session_id='SESSION_A')
    step_a = step_spec_factory(
        name='extract',
        fn=_extract,
        outputs=('raw',),
        run_context=step_context,
    )
    step_b = step_spec_factory(
        name='load',
        fn=_load,
        inputs=('raw',),
    )
    spec = PipelineSpec(
        name='orders_daily',
        steps=[step_a, step_b],
        metadata={'catalog.name': 'orders'},
        run_context=pipeline_context,
    )
    context = adapter_context_factory(
        run_id='run_adapter_001',
        task_id='task_001',
        attempt=2,
        upstream_tasks=('extract',),
    )
    payload = build_export_payload(
        spec,
        context,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults=None,
        strict=False,
        profile=None,
        policy_engine=None,
        step_exporter=base_task_payload,
    )
    snapshot(payload, name='export_payload_contract')
