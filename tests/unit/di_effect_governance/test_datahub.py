"""Tests for di_effect_governance.datahub."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
import types

import pytest

from di_effect_core.exceptions.optional import DependencyError
from di_effect_governance import datahub as datahub_module
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.catalog import CatalogEntry
from di_effect_governance.datahub import build_datahub_catalog_payload
from di_effect_governance.datahub import datahub_dataset_urn
from di_effect_governance.datahub import emit_datahub_catalog

# ============================================================================
# Helpers
# ============================================================================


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


# ============================================================================
# Tests
# ============================================================================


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
    monkeypatch.setattr(datahub_module, '_DATAHUB', FakeOptional(err))
    with pytest.raises(DependencyError):
        emit_datahub_catalog(entry, platform='snowflake')


def test_datahub_dependency_error_wrapped(monkeypatch):
    entry = build_entry()

    class FakeOptional:
        def __init__(self, exc):
            self._exc = exc

        def require(self, _feature=''):
            raise self._exc

    monkeypatch.setattr(datahub_module, '_DATAHUB', FakeOptional(RuntimeError('boom')))
    with pytest.raises(DependencyError) as excinfo:
        emit_datahub_catalog(entry, platform='snowflake')
    assert 'Failed to import datahub' in excinfo.value.message


def test_emit_datahub_catalog_maps_server_to_gms(monkeypatch):
    class FakeRestEmitter:
        last_kwargs = None

        def __init__(self, **kwargs):
            FakeRestEmitter.last_kwargs = kwargs
            self.payloads = []

        def emit(self, payload):
            self.payloads.append(payload)

    fake_module = types.ModuleType('datahub_fake')
    emitter_module = types.ModuleType('datahub_fake.emitter')
    emitter_module.DataHubRestEmitter = FakeRestEmitter
    fake_module.emitter = emitter_module
    monkeypatch.setitem(sys.modules, 'datahub_fake.emitter', emitter_module)

    entry = build_entry()
    emit_datahub_catalog(
        entry, platform='snowflake', datahub_module=fake_module, server='http://gms'
    )
    assert FakeRestEmitter.last_kwargs == {'gms_server': 'http://gms'}


def test_emit_datahub_catalog_mce_builder(monkeypatch):
    class FakeEmitter:
        def __init__(self):
            self.payloads = []

        def emit(self, payload):
            self.payloads.append(payload)

    mce_builder = types.ModuleType('fake_datahub.emitter.mce_builder')
    mce_builder.make_dataset_urn = lambda platform, name, env: f'urn:{platform}:{name}:{env}'
    mce_builder.make_dataset_urn_with_platform_instance = lambda platform, name, env, instance: (
        f'urn:{platform}:{name}:{env}:{instance}'
    )

    schema_classes = types.ModuleType('fake_datahub.metadata.schema_classes')

    class DatasetPropertiesClass:
        def __init__(self, name, description, customProperties=None):  # noqa: N803
            self.name = name
            self.description = description
            self.customProperties = customProperties

    class DatasetSnapshotClass:
        def __init__(self, urn, aspects):
            self.urn = urn
            self.aspects = aspects

    class MetadataChangeEventClass:
        def __init__(self, proposedSnapshot):  # noqa: N803
            self.proposedSnapshot = proposedSnapshot

    schema_classes.DatasetPropertiesClass = DatasetPropertiesClass
    schema_classes.DatasetSnapshotClass = DatasetSnapshotClass
    schema_classes.MetadataChangeEventClass = MetadataChangeEventClass

    fake_datahub = types.ModuleType('fake_datahub')
    fake_emitter = types.ModuleType('fake_datahub.emitter')
    fake_metadata = types.ModuleType('fake_datahub.metadata')
    monkeypatch.setitem(sys.modules, 'fake_datahub', fake_datahub)
    monkeypatch.setitem(sys.modules, 'fake_datahub.emitter', fake_emitter)
    monkeypatch.setitem(sys.modules, 'fake_datahub.metadata', fake_metadata)
    monkeypatch.setitem(sys.modules, 'fake_datahub.emitter.mce_builder', mce_builder)
    monkeypatch.setitem(sys.modules, 'fake_datahub.metadata.schema_classes', schema_classes)

    entry = build_entry()
    emitter = FakeEmitter()
    emit_datahub_catalog(
        entry,
        platform='snowflake',
        env='DEV',
        platform_instance='west',
        emitter=emitter,
        datahub_module=fake_datahub,
        emit_mce=True,
    )
    assert len(emitter.payloads) == 1
    mce = emitter.payloads[0]
    assert mce.proposedSnapshot.urn == 'urn:snowflake:orders:DEV:west'
    assert mce.proposedSnapshot.aspects[0].name == 'orders'


def test_emit_datahub_catalog_mce_no_platform_instance(monkeypatch):
    class FakeEmitter:
        def __init__(self):
            self.payloads = []

        def emit(self, payload):
            self.payloads.append(payload)

    mce_builder = types.ModuleType('fake_datahub_noinst.emitter.mce_builder')
    mce_builder.make_dataset_urn = lambda platform, name, env: f'urn:{platform}:{name}:{env}'
    mce_builder.make_dataset_urn_with_platform_instance = lambda platform, name, env, instance: (
        f'urn:{platform}:{name}:{env}:{instance}'
    )

    schema_classes = types.ModuleType('fake_datahub_noinst.metadata.schema_classes')

    class DatasetPropertiesClass:
        def __init__(self, name, description, customProperties=None):  # noqa: N803
            self.name = name
            self.description = description
            self.customProperties = customProperties

    class DatasetSnapshotClass:
        def __init__(self, urn, aspects):
            self.urn = urn
            self.aspects = aspects

    class MetadataChangeEventClass:
        def __init__(self, proposedSnapshot):  # noqa: N803
            self.proposedSnapshot = proposedSnapshot

    schema_classes.DatasetPropertiesClass = DatasetPropertiesClass
    schema_classes.DatasetSnapshotClass = DatasetSnapshotClass
    schema_classes.MetadataChangeEventClass = MetadataChangeEventClass

    fake_datahub = types.ModuleType('fake_datahub_noinst')
    fake_emitter = types.ModuleType('fake_datahub_noinst.emitter')
    fake_metadata = types.ModuleType('fake_datahub_noinst.metadata')
    monkeypatch.setitem(sys.modules, 'fake_datahub_noinst', fake_datahub)
    monkeypatch.setitem(sys.modules, 'fake_datahub_noinst.emitter', fake_emitter)
    monkeypatch.setitem(sys.modules, 'fake_datahub_noinst.metadata', fake_metadata)
    monkeypatch.setitem(sys.modules, 'fake_datahub_noinst.emitter.mce_builder', mce_builder)
    monkeypatch.setitem(sys.modules, 'fake_datahub_noinst.metadata.schema_classes', schema_classes)

    entry = build_entry()
    emitter = FakeEmitter()
    emit_datahub_catalog(
        entry,
        platform='snowflake',
        env='DEV',
        platform_instance=None,
        custom_properties={'tier': 'gold'},
        emitter=emitter,
        datahub_module=fake_datahub,
        emit_mce=True,
    )
    assert emitter.payloads
    mce = emitter.payloads[0]
    assert mce.proposedSnapshot.urn == 'urn:snowflake:orders:DEV'
    assert mce.proposedSnapshot.aspects[0].customProperties['tier'] == 'gold'


def test_emit_datahub_catalog_mce_import_error(monkeypatch):
    fake_datahub = types.ModuleType('fake_datahub_missing')

    def _raise_import(name):
        raise ImportError('boom')

    monkeypatch.setattr(importlib, 'import_module', _raise_import)
    entry = build_entry()

    class FakeEmitter:
        def emit(self, _payload):
            return None

    with pytest.raises(AttributeError, match='Failed to import datahub schema classes'):
        emit_datahub_catalog(
            entry,
            platform='snowflake',
            datahub_module=fake_datahub,
            emitter=FakeEmitter(),
            emit_mce=True,
        )


def test_emit_datahub_catalog_rest_emitter_import(monkeypatch):
    class FakeEmitter:
        last_kwargs = None

        def __init__(self, **kwargs):
            FakeEmitter.last_kwargs = kwargs
            self.payloads = []

        def emit(self, payload):
            self.payloads.append(payload)

    fake_datahub = types.ModuleType('datahub_rest')
    emitter_module = types.ModuleType('datahub_rest.emitter')
    rest_module = types.ModuleType('datahub_rest.emitter.rest_emitter')
    rest_module.DataHubRestEmitter = FakeEmitter
    monkeypatch.setitem(sys.modules, 'datahub_rest', fake_datahub)
    monkeypatch.setitem(sys.modules, 'datahub_rest.emitter', emitter_module)
    monkeypatch.setitem(sys.modules, 'datahub_rest.emitter.rest_emitter', rest_module)

    entry = build_entry()
    payload = emit_datahub_catalog(
        entry,
        platform='snowflake',
        datahub_module=fake_datahub,
        server='http://datahub',
    )
    assert payload['name'] == 'orders'
    assert FakeEmitter.last_kwargs == {'gms_server': 'http://datahub'}


def test_emit_datahub_catalog_rest_emitter_import_failure(monkeypatch):
    class FakeEmitter:
        last_instance = None

        def __init__(self, **_kwargs):
            self.payloads = []
            FakeEmitter.last_instance = self

        def emit(self, payload):
            self.payloads.append(payload)

    fake_datahub = types.ModuleType('datahub_fallback')
    emitter_module = types.ModuleType('datahub_fallback.emitter')
    emitter_module.DataHubRestEmitter = FakeEmitter
    fake_datahub.emitter = emitter_module
    monkeypatch.setitem(sys.modules, 'datahub_fallback', fake_datahub)
    monkeypatch.setitem(sys.modules, 'datahub_fallback.emitter', emitter_module)

    original_import = importlib.import_module

    def _import(name, *args, **kwargs):
        if name == 'datahub_fallback.emitter.rest_emitter':
            raise ImportError('boom')
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(importlib, 'import_module', _import)
    entry = build_entry()
    payload = emit_datahub_catalog(entry, platform='snowflake', datahub_module=fake_datahub)
    assert FakeEmitter.last_instance.payloads == [payload]


def test_emit_datahub_catalog_rest_emitter_attribute(monkeypatch):
    class FakeEmitter:
        last_instance = None

        def __init__(self, **_kwargs):
            self.payloads = []
            FakeEmitter.last_instance = self

        def emit(self, payload):
            self.payloads.append(payload)

    fake_datahub = types.ModuleType('datahub_attr')
    emitter_module = types.ModuleType('datahub_attr.emitter')
    rest_module = types.ModuleType('datahub_attr.emitter.rest_emitter')
    rest_module.DataHubRestEmitter = FakeEmitter
    emitter_module.rest_emitter = rest_module
    fake_datahub.emitter = emitter_module
    monkeypatch.setitem(sys.modules, 'datahub_attr', fake_datahub)
    monkeypatch.setitem(sys.modules, 'datahub_attr.emitter', emitter_module)
    monkeypatch.setitem(sys.modules, 'datahub_attr.emitter.rest_emitter', rest_module)

    entry = build_entry()
    payload = emit_datahub_catalog(entry, platform='snowflake', datahub_module=fake_datahub)
    assert FakeEmitter.last_instance.payloads == [payload]
