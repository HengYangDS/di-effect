"""Tests for di facade helpers."""

from di_effect_core.di import di
from di_effect_core.global_cache import clear_global_cache
from di_effect_core.injector import DIConfig
from di_effect_core.injector import Injector
from di_effect_core.keys import NameKey


class Service:
    pass


def test_di_facade_creates_default_injector_and_registers():
    di._default_injector = None

    @di.register
    class Foo:
        pass

    assert isinstance(di.resolve(Foo), Foo)

    def compute(foo: Foo) -> int:
        return 1 if isinstance(foo, Foo) else 0

    computation = di.injectable(compute)
    assert di.run(computation).unwrap() == 1
    di._default_injector = None


def test_di_facade_register_cached_and_alias():
    clear_global_cache()
    config = DIConfig(use_global_cache=True, cache_maxsize=4, cache_ttl=30)
    injector = Injector(config=config)
    di.use(injector)
    di._default_injector = injector

    created = []

    def factory():
        created.append(True)
        return Service()

    di.register_cached(Service, factory)
    first = di.resolve(Service)
    second = di.resolve(Service)
    assert first is second
    assert len(created) == 1

    alias_key = NameKey('service.alias')
    di.alias(alias_key, Service)
    assert isinstance(di.resolve(alias_key), Service)
    di._default_injector = None
    clear_global_cache()


def test_di_facade_reset_clears_default_injector():
    injector = Injector()
    di.use(injector)
    assert di._default_injector is injector

    di.reset()
    assert di._default_injector is None
