"""Tests for orchestration export helpers."""

from di_effect_data.metadata import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step
from di_effect_orchestration.export import base_task_payload
from di_effect_orchestration.export import build_export_payload


@step(
    outputs=('value',),
    metadata={'quality.checks': ['row_count']},
)
def extract() -> int:
    return 1


def test_build_export_payload_includes_pipeline_policy():
    spec = (
        pipeline('demo')
        .metadata({'audit.sink': 'openlineage', 'ownership.team': 'data-platform'})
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
