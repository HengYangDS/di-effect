"""Tests for di facade helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.di import di
from di_effect_core.global_cache import clear_global_cache
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector
from di_effect_core.keys import NameKey
from di_effect_core.markers import Inject
from di_effect_core.result.core import Result

# ============================================================================
# Helpers
# ============================================================================


class Service:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_di_facade_registers_with_explicit_injector():
    di.reset()
    injector = Injector()
    di.use(injector)

    @di.register
    class Foo:
        pass

    assert isinstance(di.resolve(Foo), Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1 if isinstance(foo, Foo) else 0)

    computation = di.injectable(compute)
    assert di.run(computation).unwrap() == 1
    di.reset()


def test_di_facade_register_cached_and_alias():
    clear_global_cache()
    config = DIConfig(use_global_cache=True, cache_maxsize=4, cache_ttl=30)
    injector = Injector(config=config)
    di.use(injector)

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
    di.reset()
    clear_global_cache()


def test_di_facade_reset_clears_default_injector():
    injector = Injector()
    di.use(injector)
    assert di._default_injector is injector

    di.reset()
    assert di._default_injector is None
