"""Contract tests for orchestration adapter manifests and exports."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.runtime.context import AdapterContext
from di_effect_orchestration.contracts.adapters import CAP_EXPORT
from di_effect_orchestration.contracts.adapters import CAP_EXPORT_FORMAT_DAG
from di_effect_orchestration.contracts.adapters import CAP_EXPORT_FORMAT_DEFINITION
from di_effect_orchestration.contracts.adapters import CAP_EXPORT_FORMAT_PAYLOAD
from di_effect_orchestration.contracts.adapters import AdapterManifest
from di_effect_orchestration.contracts.assertions import assert_export_deterministic
from di_effect_orchestration.contracts.assertions import assert_export_format_errors
from di_effect_orchestration.contracts.assertions import assert_manifest
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.platforms.dagster import DagsterAdapter
from di_effect_orchestration.platforms.dolphinscheduler import DolphinSchedulerAdapter
from di_effect_orchestration.platforms.prefect import PrefectAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source

# ============================================================================
# Tests
# ============================================================================


def test_adapter_contracts(pipeline_spec_factory: object) -> None:
    spec = pipeline_spec_factory()
    compiled = compile_orchestration_source(spec, None, strict=False, profile='base')
    adapters = (
        AirflowAdapter(),
        DagsterAdapter(),
        PrefectAdapter(),
        DolphinSchedulerAdapter(),
    )
    for adapter in adapters:
        assert_manifest(adapter)
        assert_export_deterministic(adapter, compiled)
        assert_export_format_errors(adapter, compiled)


def test_adapter_manifest_export_formats() -> None:
    assert_manifest(AirflowAdapter(), require_formats=('dict', 'dag'))
    assert_manifest(DagsterAdapter(), require_formats=('dict', 'job', 'definitions'))
    assert_manifest(PrefectAdapter(), require_formats=('dict', 'flow', 'deployment'))
    assert_manifest(DolphinSchedulerAdapter(), require_formats=('dict', 'payload', 'definition'))


def test_adapter_manifest_capabilities() -> None:
    manifest = AirflowAdapter().manifest()
    assert CAP_EXPORT_FORMAT_DAG in manifest.capabilities

    manifest = DolphinSchedulerAdapter().manifest()
    assert CAP_EXPORT_FORMAT_PAYLOAD in manifest.capabilities
    assert CAP_EXPORT_FORMAT_DEFINITION in manifest.capabilities


def test_assert_manifest_rejects_invalid_manifest() -> None:
    class DummyAdapter:
        def manifest(self) -> object:
            return {'name': 'bad'}

    with pytest.raises(TypeError):
        assert_manifest(DummyAdapter())


def test_assert_manifest_missing_capabilities() -> None:
    class DummyAdapter:
        def manifest(self) -> object:
            return AdapterManifest(
                name='demo',
                adapter_type='orchestration',
                export_formats=('dict',),
                capabilities=(),
            )

    with pytest.raises(AssertionError, match='missing capabilities'):
        assert_manifest(DummyAdapter())


def test_assert_manifest_missing_formats() -> None:
    class DummyAdapter:
        def manifest(self) -> object:
            return AdapterManifest(
                name='demo',
                adapter_type='orchestration',
                export_formats=(),
                capabilities=(CAP_EXPORT,),
            )

    with pytest.raises(AssertionError, match='missing export formats'):
        assert_manifest(DummyAdapter(), require_formats=('dict',))


def test_assert_export_payload_missing_keys() -> None:
    with pytest.raises(AssertionError, match='export payload missing keys'):
        from di_effect_orchestration.contracts.assertions import assert_export_payload

        assert_export_payload({})


def test_assert_export_deterministic_requires_stable_payload(pipeline_spec_factory: object) -> None:
    spec = pipeline_spec_factory()
    compiled = compile_orchestration_source(spec, None, strict=False, profile='base')

    class DummyAdapter:
        def manifest(self) -> object:
            return AdapterManifest(
                name='demo',
                adapter_type='orchestration',
                export_formats=('dict',),
                capabilities=(CAP_EXPORT,),
            )

        def export(self, _spec: object, **_kwargs: object) -> object:
            return {'value': object()}

    with pytest.raises(AssertionError, match='deterministic'):
        assert_export_deterministic(DummyAdapter(), compiled)


def test_assert_export_format_errors_requires_value_error(pipeline_spec_factory: object) -> None:
    spec = pipeline_spec_factory()
    compiled = compile_orchestration_source(spec, None, strict=False, profile='base')

    class DummyAdapter:
        def manifest(self) -> object:
            return AdapterManifest(
                name='demo',
                adapter_type='orchestration',
                export_formats=('dict',),
                capabilities=(CAP_EXPORT,),
            )

        def export(self, _spec: object, **_kwargs: object) -> object:
            return {'nodes': [], 'edges': [], 'pipeline_metadata': {}, 'tasks': {}, 'context': {}}

    with pytest.raises(AssertionError, match='reject unknown'):
        assert_export_format_errors(DummyAdapter(), compiled)


def test_assert_export_format_errors_handles_existing_bad_format(
    pipeline_spec_factory: object,
) -> None:
    spec = pipeline_spec_factory()
    compiled = compile_orchestration_source(spec, None, strict=False, profile='base')

    class DummyAdapter:
        def manifest(self) -> object:
            return AdapterManifest(
                name='demo',
                adapter_type='orchestration',
                export_formats=('dict', 'invalid.format'),
                capabilities=(CAP_EXPORT,),
            )

        def export(self, _spec: object, **kwargs: object) -> object:
            if kwargs.get('export_format', '').startswith('invalid.format'):
                raise ValueError('bad format')
            return {'nodes': [], 'edges': [], 'pipeline_metadata': {}, 'tasks': {}, 'context': {}}

    assert_export_format_errors(DummyAdapter(), compiled)


def test_adapters_export_precompiled_source_without_recompile(
    monkeypatch: pytest.MonkeyPatch, pipeline_spec_factory: object
) -> None:
    spec = pipeline_spec_factory()
    context = AdapterContext(run_id='adapter_demo', task_id='task_demo')
    compiled = compile_orchestration_source(
        spec,
        context,
        registry=DEFAULT_METADATA_REGISTRY,
        defaults=None,
        strict=True,
        profile='base',
        policy_engine=None,
    )

    adapters = (
        AirflowAdapter(),
        DagsterAdapter(),
        PrefectAdapter(),
        DolphinSchedulerAdapter(),
    )

    expected_exports = {adapter.manifest().name: adapter.export(compiled) for adapter in adapters}

    import di_effect_orchestration.runtime.compilation as orchestration_compilation

    monkeypatch.setattr(
        orchestration_compilation,
        'compile_orchestration_source',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected recompile')),
    )

    for adapter in adapters:
        assert expected_exports[adapter.manifest().name] == adapter.export(compiled)


def test_adapters_reject_raw_pipeline_specs_for_export(pipeline_spec_factory: object) -> None:
    spec = pipeline_spec_factory()
    adapters = (
        AirflowAdapter(),
        DagsterAdapter(),
        PrefectAdapter(),
        DolphinSchedulerAdapter(),
    )

    for adapter in adapters:
        with pytest.raises(TypeError, match='CompiledOrchestrationSource'):
            adapter.export(spec)  # type: ignore[arg-type]


def test_adapters_preserve_compiled_asset_bindings() -> None:
    @step(outputs=('ds://orders/raw',))
    def extract_orders() -> int:
        return 1

    @step(inputs=('ds://orders/raw',), outputs=('ds://orders/curated',))
    def load_orders(_value: int) -> int:
        return 2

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
    adapters = (
        AirflowAdapter(),
        DagsterAdapter(),
        PrefectAdapter(),
        DolphinSchedulerAdapter(),
    )
    compiled = compile_orchestration_source(spec, None)

    for adapter in adapters:
        payload = adapter.export(compiled)
        extract_task, load_task = payload['tasks']
        assert extract_task['assets']['outputs'] == (
            {
                'name': 'ds://orders/raw',
                'key': ('orders', 'raw'),
                'kind': 'dataset',
            },
        )
        assert load_task['assets']['inputs'] == (
            {
                'name': 'ds://orders/raw',
                'key': ('orders', 'raw'),
                'kind': 'dataset',
            },
        )
