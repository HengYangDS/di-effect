"""Tests for di_effect_governance.datahub."""

import pytest

from di_effect_core.exceptions import DependencyError
from di_effect_governance import datahub as datahub_module
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.catalog import CatalogEntry
from di_effect_governance.datahub import build_datahub_catalog_payload
from di_effect_governance.datahub import datahub_dataset_urn
from di_effect_governance.datahub import emit_datahub_catalog


class FakeEmitter:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.payloads = []

    def emit(self, payload):
        self.payloads.append(payload)


class FakeDatahubEmitter(FakeEmitter):
    last_instance = None

    def __init__(self, **kwargs):
        super(FakeDatahubEmitter, self).__init__(**kwargs)
        FakeDatahubEmitter.last_instance = self


class FakeDatahubModule:
    DatahubRestEmitter = FakeDatahubEmitter


def build_entry():
    asset = DataAssetRef(
        name='orders',
        owner='data-team',
        tags=('pii',),
        metadata={'domain': 'sales'},
    )
    return CatalogEntry(
        asset=asset,
        description='Orders dataset',
        schema={'fields': [{'name': 'order_id'}]},
        metadata={'retention': '365d'},
    )


def test_datahub_dataset_urn():
    urn = datahub_dataset_urn('snowflake', 'orders', env='DEV')
    assert urn == 'urn:li:dataset:(urn:li:dataPlatform:snowflake,orders,DEV)'


def test_build_datahub_catalog_payload_merges_metadata():
    entry = build_entry()
    payload = build_datahub_catalog_payload(
        entry,
        platform='snowflake',
        env='DEV',
        platform_instance='west',
        custom_properties={'tier': 'gold'},
    )
    assert payload['name'] == 'orders'
    assert payload['platform'] == 'snowflake'
    assert payload['env'] == 'DEV'
    assert payload['platform_instance'] == 'west'
    assert payload['tags'] == ['pii']
    assert payload['schema'] == {'fields': [{'name': 'order_id'}]}
    assert payload['metadata'] == {
        'retention': '365d',
        'domain': 'sales',
        'tier': 'gold',
    }


def test_emit_datahub_catalog_with_emitter():
    entry = build_entry()
    emitter = FakeEmitter()
    payload = emit_datahub_catalog(entry, platform='snowflake', emitter=emitter)
    assert emitter.payloads == [payload]


def test_emit_datahub_catalog_with_factory():
    entry = build_entry()
    holder = {}

    def factory():
        emitter = FakeEmitter()
        holder['emitter'] = emitter
        return emitter

    payload = emit_datahub_catalog(entry, platform='snowflake', emitter_factory=factory)
    assert holder['emitter'].payloads == [payload]


def test_emit_datahub_catalog_with_module():
    entry = build_entry()
    payload = emit_datahub_catalog(
        entry,
        platform='snowflake',
        datahub_module=FakeDatahubModule,
        server='http://datahub',
    )
    assert FakeDatahubEmitter.last_instance.payloads == [payload]
    assert FakeDatahubEmitter.last_instance.kwargs == {'server': 'http://datahub'}


def test_emit_datahub_catalog_requires_emit():
    entry = build_entry()

    class NoEmit:
        pass

    with pytest.raises(AttributeError):
        emit_datahub_catalog(entry, platform='snowflake', emitter=NoEmit())


def test_emit_datahub_catalog_missing_emitter_class():
    entry = build_entry()

    class EmptyModule:
        pass

    with pytest.raises(AttributeError):
        emit_datahub_catalog(entry, platform='snowflake', datahub_module=EmptyModule)


def test_datahub_dependency_error_passthrough(monkeypatch):
    entry = build_entry()

    class FakeOptional:
        def __init__(self, exc):
            self._exc = exc

        def require(self, _feature=''):
            raise self._exc

    err = DependencyError('missing')
    monkeypatch.setattr(datahub_module, 'DATAHUB', FakeOptional(err))
    with pytest.raises(DependencyError):
        emit_datahub_catalog(entry, platform='snowflake')


def test_datahub_dependency_error_wrapped(monkeypatch):
    entry = build_entry()

    class FakeOptional:
        def __init__(self, exc):
            self._exc = exc

        def require(self, _feature=''):
            raise self._exc

    monkeypatch.setattr(datahub_module, 'DATAHUB', FakeOptional(RuntimeError('boom')))
    with pytest.raises(DependencyError) as excinfo:
        emit_datahub_catalog(entry, platform='snowflake')
    assert 'Failed to import datahub' in excinfo.value.message
