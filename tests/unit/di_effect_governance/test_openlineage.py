"""Tests for di_effect_governance.lineage.openlineage."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

import di_effect_governance.lineage.openlineage as openlineage_module
import di_effect_governance.runtime.integrations.dependencies as governance_deps
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.lineage.openlineage import emit_openlineage_event
from di_effect_governance.lineage.openlineage import openlineage_dataset
from di_effect_governance.lineage.openlineage import openlineage_run_event
from di_effect_governance.runtime.integrations.registry import INTEGRATION_OPENLINEAGE
from tests._namespace import TestNamespace

# ============================================================================
# Fakes
# ============================================================================


class FakeClient:
    def __init__(self) -> None:
        self.events = []

    def emit(self, event: object) -> None:
        self.events.append(event)


class FakeOpenLineageClient(FakeClient):
    last_instance = None

    def __init__(self) -> None:
        super().__init__()
        FakeOpenLineageClient.last_instance = self


class FakeOpenLineageModule:
    OpenLineageClient = FakeOpenLineageClient


# ============================================================================
# Private Helpers
# ============================================================================


def patch_dependency(
    monkeypatch: pytest.MonkeyPatch, integration: object, optional_dependency: object
) -> None:
    dependencies = dict(governance_deps._GOVERNANCE_DEPENDENCIES)
    probe = dependencies[integration]
    dependencies[integration] = OptionalDependencyProbe(
        dependency_id=probe.dependency_id,
        distribution=probe.distribution,
        import_path=probe.import_path,
        optional_dependency=optional_dependency,
    )
    monkeypatch.setattr(governance_deps, '_GOVERNANCE_DEPENDENCIES', dependencies)


# ============================================================================
# Tests
# ============================================================================


def test_openlineage_dataset_defaults() -> None:
    asset = DataAssetRef(name='orders')
    payload = openlineage_dataset(asset)
    assert payload['namespace'] == 'default'
    assert payload['name'] == 'orders'


def test_openlineage_dataset_facets_and_string_asset() -> None:
    payload = openlineage_dataset('orders', facets={'schema': {'fields': 1}})
    assert payload['name'] == 'orders'
    assert payload['facets'] == {'schema': {'fields': 1}}


def test_openlineage_run_event_payload() -> None:
    inputs = [DataAssetRef(name='raw')]
    outputs = [DataAssetRef(name='curated')]
    event = openlineage_run_event(
        'START',
        run_id='run-1',
        job_name='etl',
        inputs=inputs,
        outputs=outputs,
    )
    assert event['eventType'] == 'START'
    assert event['run']['runId'] == 'run-1'
    assert event['job']['name'] == 'etl'
    assert len(event['inputs']) == 1
    assert len(event['outputs']) == 1


def test_openlineage_run_event_facets() -> None:
    event = openlineage_run_event(
        'START',
        run_id='run-1',
        job_name='etl',
        run_facets={'ir': {'pipeline.ir.hash': 'sha256:abc'}},
        job_facets={'meta': {'team': 'data'}},
    )
    assert event['run']['facets']['ir']['pipeline.ir.hash'] == 'sha256:abc'
    assert event['job']['facets']['meta']['team'] == 'data'


def test_openlineage_run_event_ir_envelope() -> None:
    event = openlineage_run_event(
        'START',
        run_id='run-1',
        job_name='etl',
        ir_envelope={'pipeline.ir.hash': 'sha256:abc'},
    )
    assert event['run']['facets']['ir']['pipeline.ir.hash'] == 'sha256:abc'


def test_emit_openlineage_event_with_client() -> None:
    client = FakeClient()
    payload = {'eventType': 'COMPLETE'}
    result = emit_openlineage_event(payload, client=client)
    assert result == payload
    assert client.events == [payload]


def test_emit_openlineage_event_with_module() -> None:
    payload = {'eventType': 'START'}
    result = emit_openlineage_event(payload, openlineage_module=FakeOpenLineageModule)
    assert result == payload
    assert FakeOpenLineageClient.last_instance.events == [payload]


def test_emit_openlineage_event_imports_real_client_submodule(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = {'eventType': 'START'}

    class ClientModule:
        OpenLineageClient = FakeOpenLineageClient

    def fake_import_sdk(module_name: str, *, label: str) -> object:
        assert label == 'openlineage'
        if module_name == 'openlineage.client':
            return ClientModule
        raise ImportError(module_name)

    monkeypatch.setattr(openlineage_module, 'import_sdk', fake_import_sdk)

    result = emit_openlineage_event(
        payload,
        openlineage_module=TestNamespace(__name__='openlineage'),
    )

    assert result == payload
    assert FakeOpenLineageClient.last_instance.events == [payload]


def test_emit_openlineage_event_requires_emit() -> None:
    payload = {'eventType': 'START'}

    class NoEmit:
        pass

    with pytest.raises(AttributeError):
        emit_openlineage_event(payload, client=NoEmit())


def test_emit_openlineage_event_client_not_found() -> None:
    payload = {'eventType': 'START'}

    class EmptyModule:
        pass

    with pytest.raises(AttributeError):
        emit_openlineage_event(payload, openlineage_module=EmptyModule)


def test_openlineage_dependency_error_passthrough(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {'eventType': 'START'}

    class FakeOptional:
        def __init__(self, exc: object) -> None:
            self._exc = exc

        def require(self, _feature: object = '') -> NoReturn:
            raise self._exc

    err = DependencyError('missing')
    patch_dependency(monkeypatch, INTEGRATION_OPENLINEAGE, FakeOptional(err))
    with pytest.raises(DependencyError):
        emit_openlineage_event(payload)


def test_openlineage_dependency_error_wrapped(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {'eventType': 'START'}

    class FakeOptional:
        def __init__(self, exc: object) -> None:
            self._exc = exc

        def require(self, _feature: object = '') -> NoReturn:
            raise self._exc

    patch_dependency(monkeypatch, INTEGRATION_OPENLINEAGE, FakeOptional(RuntimeError('boom')))
    with pytest.raises(DependencyError) as excinfo:
        emit_openlineage_event(payload)
    assert 'Failed to import openlineage' in excinfo.value.message
