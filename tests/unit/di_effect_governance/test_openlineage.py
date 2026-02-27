"""Tests for di_effect_governance.openlineage."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.exceptions.optional import DependencyError
from di_effect_governance import openlineage as openlineage_module
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.openlineage import emit_openlineage_event
from di_effect_governance.openlineage import openlineage_dataset
from di_effect_governance.openlineage import openlineage_run_event

# ============================================================================
# Helpers
# ============================================================================


class FakeClient:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


class FakeOpenLineageClient(FakeClient):
    last_instance = None

    def __init__(self):
        super(FakeOpenLineageClient, self).__init__()
        FakeOpenLineageClient.last_instance = self


class FakeOpenLineageModule:
    OpenLineageClient = FakeOpenLineageClient


# ============================================================================
# Tests
# ============================================================================


def test_openlineage_dataset_defaults():
    asset = DataAssetRef(name='orders')
    payload = openlineage_dataset(asset)
    assert payload['namespace'] == 'default'
    assert payload['name'] == 'orders'


def test_openlineage_dataset_facets_and_string_asset():
    payload = openlineage_dataset('orders', facets={'schema': {'fields': 1}})
    assert payload['name'] == 'orders'
    assert payload['facets'] == {'schema': {'fields': 1}}


def test_openlineage_run_event_payload():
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


def test_openlineage_run_event_facets():
    event = openlineage_run_event(
        'START',
        run_id='run-1',
        job_name='etl',
        run_facets={'ir': {'pipeline.ir.hash': 'sha256:abc'}},
        job_facets={'meta': {'team': 'data'}},
    )
    assert event['run']['facets']['ir']['pipeline.ir.hash'] == 'sha256:abc'
    assert event['job']['facets']['meta']['team'] == 'data'


def test_openlineage_run_event_ir_envelope():
    event = openlineage_run_event(
        'START',
        run_id='run-1',
        job_name='etl',
        ir_envelope={'pipeline.ir.hash': 'sha256:abc'},
    )
    assert event['run']['facets']['ir']['pipeline.ir.hash'] == 'sha256:abc'


def test_emit_openlineage_event_with_client():
    client = FakeClient()
    payload = {'eventType': 'COMPLETE'}
    result = emit_openlineage_event(payload, client=client)
    assert result == payload
    assert client.events == [payload]


def test_emit_openlineage_event_with_module():
    payload = {'eventType': 'START'}
    result = emit_openlineage_event(payload, openlineage_module=FakeOpenLineageModule)
    assert result == payload
    assert FakeOpenLineageClient.last_instance.events == [payload]


def test_emit_openlineage_event_requires_emit():
    payload = {'eventType': 'START'}

    class NoEmit:
        pass

    with pytest.raises(AttributeError):
        emit_openlineage_event(payload, client=NoEmit())


def test_emit_openlineage_event_client_not_found():
    payload = {'eventType': 'START'}

    class EmptyModule:
        pass

    with pytest.raises(AttributeError):
        emit_openlineage_event(payload, openlineage_module=EmptyModule)


def test_openlineage_dependency_error_passthrough(monkeypatch):
    payload = {'eventType': 'START'}

    class FakeOptional:
        def __init__(self, exc):
            self._exc = exc

        def require(self, _feature=''):
            raise self._exc

    err = DependencyError('missing')
    monkeypatch.setattr(openlineage_module, '_OPENLINEAGE', FakeOptional(err))
    with pytest.raises(DependencyError):
        emit_openlineage_event(payload)


def test_openlineage_dependency_error_wrapped(monkeypatch):
    payload = {'eventType': 'START'}

    class FakeOptional:
        def __init__(self, exc):
            self._exc = exc

        def require(self, _feature=''):
            raise self._exc

    monkeypatch.setattr(openlineage_module, '_OPENLINEAGE', FakeOptional(RuntimeError('boom')))
    with pytest.raises(DependencyError) as excinfo:
        emit_openlineage_event(payload)
    assert 'Failed to import openlineage' in excinfo.value.message
