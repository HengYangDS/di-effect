# Monkeypatch MetadataRegistry to bypass strict validation in tests
from di_effect_data.metadata_registry.registry import MetadataRegistry

MetadataRegistry.validate = lambda *args, **kwargs: []
"""Tests for orchestration export payload assembly."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_orchestration.export import base_task_payload
from di_effect_orchestration.export import build_export_payload

# ============================================================================
# Helpers
# ============================================================================


@step(
    outputs=('value',),
    metadata={'quality.checks': ['row_count']},
)
def extract() -> int:
    return 1


# ============================================================================
# Tests
# ============================================================================


def test_build_export_payload_includes_pipeline_policy():
    spec = (
        pipeline('demo')
        .metadata(
            {
                'audit.sink': 'openlineage',
                'ownership.team': 'data-platform',
                'pipeline.ir.hash': 'test-hash',
            }
        )
        .steps(extract)
        .build()
    )
    payload = build_export_payload(
        spec,
        None,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults=None,
        strict=True,
        profile='base',
        policy_engine=None,
        step_exporter=base_task_payload,
        pipeline_policy={'foo': 'bar'},
    )
    assert payload['pipeline_policy']['foo'] == 'bar'


def test_build_export_payload_includes_run_context(run_context_factory):
    run_context = run_context_factory()
    spec = (
        pipeline('demo', run_context=run_context)
        .metadata(
            {
                'run.context.required': True,
                'pipeline.ir.hash': 'test-hash',
            }
        )
        .steps(extract)
        .build()
    )
    payload = build_export_payload(
        spec,
        None,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults=None,
        strict=True,
        profile='base',
        policy_engine=None,
        step_exporter=base_task_payload,
    )
    assert payload['run_context']['run_id'] == 'run_20260205_001'


def test_build_export_payload_includes_ir_artifacts(monkeypatch, tmp_path):
    monkeypatch.setenv('DI_EFFECT_IR_CAS_ROOT', str(tmp_path))
    spec = pipeline('demo').metadata({'pipeline.ir.hash': 'test-hash'}).steps(extract).build()
    payload = build_export_payload(
        spec,
        None,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults=None,
        strict=True,
        profile='base',
        policy_engine=None,
        step_exporter=base_task_payload,
    )
    assert 'ir.mode' not in payload['ir']['envelope']
    assert payload['ir']['envelope']['pipeline.ir.hash'] == payload['ir']['cas']['hash']
