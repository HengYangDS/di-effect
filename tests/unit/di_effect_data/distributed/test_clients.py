"""Tests for di_effect_data.distributed.clients."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.keys.core import NameKey
from di_effect_core.scope.manager import ScopeManager
from di_effect_data.distributed.clients import create_dask_client
from di_effect_data.distributed.clients import dask_client_scope
from di_effect_data.distributed.clients import get_distributed_client
from di_effect_data.distributed.clients import init_ray
from di_effect_data.distributed.clients import ray_runtime_scope
from di_effect_data.distributed.clients import shutdown_ray

# ============================================================================
# Tests
# ============================================================================


def test_create_dask_client_with_scheduler():
    created = {}

    class FakeClient:
        def __init__(self, address=None, **kwargs):
            created['address'] = address
            created['kwargs'] = kwargs

    class FakeDask:
        Client = FakeClient

    client = create_dask_client('tcp://scheduler', dask_module=FakeDask, timeout=5)
    assert isinstance(client, FakeClient)
    assert created['address'] == 'tcp://scheduler'
    assert created['kwargs'] == {'timeout': 5}


def test_create_dask_client_missing_factory():
    class FakeDask:
        Client = None

    with pytest.raises(AttributeError):
        create_dask_client(dask_module=FakeDask)


def test_create_dask_client_without_scheduler():
    created = {}

    class FakeClient:
        def __init__(self, **kwargs):
            created['kwargs'] = kwargs

    class FakeDask:
        Client = FakeClient

    client = create_dask_client(dask_module=FakeDask, threads=2)
    assert isinstance(client, FakeClient)
    assert created['kwargs'] == {'threads': 2}


def test_dask_client_scope_binds_and_closes():
    created = {}

    class FakeClient:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    class FakeDask:
        Client = FakeClient

    with dask_client_scope(dask_module=FakeDask) as client:
        assert get_distributed_client() is client
        ScopeManager.set_request_instance(NameKey('extra'), 'value')
        assert ScopeManager.get_request_instance(NameKey('extra')) == 'value'

    assert client.closed is True
    assert get_distributed_client() is None


def test_dask_client_scope_custom_close():
    calls = []

    class FakeClient:
        def __init__(self):
            self.closed = False

    class FakeDask:
        Client = FakeClient

    def close(client):
        calls.append(client)

    with dask_client_scope(dask_module=FakeDask, close=close) as client:
        assert get_distributed_client() is client

    assert calls == [client]


def test_dask_client_scope_no_close_method():
    class FakeClient:
        pass

    class FakeDask:
        Client = FakeClient

    with dask_client_scope(dask_module=FakeDask) as client:
        assert get_distributed_client() is client


def test_init_ray_with_address():
    calls = []

    class FakeRay:
        def init(self, **kwargs):
            calls.append(kwargs)
            return 'ready'

    result = init_ray(address='auto', ray_module=FakeRay())
    assert result == 'ready'
    assert calls == [{'address': 'auto'}]


def test_init_ray_missing_factory():
    class FakeRay:
        init = None

    with pytest.raises(AttributeError):
        init_ray(ray_module=FakeRay())


def test_ray_runtime_scope_shutdown():
    calls = []

    class FakeRay:
        def init(self, **kwargs):
            calls.append(('init', kwargs))
            return 'ready'

        def shutdown(self):
            calls.append(('shutdown', None))

    module = FakeRay()
    with ray_runtime_scope(ray_module=module, log_to_driver=False) as result:
        assert result == 'ready'

    assert calls == [
        ('init', {'log_to_driver': False}),
        ('shutdown', None),
    ]


def test_shutdown_ray_missing_shutdown():
    class FakeRay:
        def init(self, **kwargs):
            return 'ready'

    shutdown_ray(ray_module=FakeRay())
