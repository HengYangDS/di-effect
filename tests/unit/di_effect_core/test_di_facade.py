"""Tests for di facade helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.global_cache import clear_global_cache
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import NameKey
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.runtime.di import di

# ============================================================================
# Private Helpers
# ============================================================================


class Service:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_di_facade_registers_with_explicit_injector() -> None:
    injector = Injector()
    di_ctx = di.use(injector)

    @di_ctx.register
    class Foo:
        pass

    assert isinstance(di_ctx.resolve(Foo), Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1 if isinstance(foo, Foo) else 0)

    computation = di.injectable(compute)
    assert di_ctx.run(computation).unwrap() == 1


def test_di_facade_register_cached_and_alias() -> None:
    clear_global_cache()
    config = DIConfig(use_global_cache=True, cache_maxsize=4, cache_ttl=30)
    injector = Injector(config=config)
    di_ctx = di.use(injector)

    created = []

    def factory() -> object:
        created.append(True)
        return Service()

    di_ctx.register_cached(Service, factory)
    first = di_ctx.resolve(Service)
    second = di_ctx.resolve(Service)
    assert first is second
    assert len(created) == 1

    alias_key = NameKey('service.alias')
    di_ctx.alias(alias_key, Service)
    assert isinstance(di_ctx.resolve(alias_key), Service)
    clear_global_cache()


def test_di_facade_use_returns_context() -> None:
    injector = Injector()
    di_ctx = di.use(injector)
    assert di_ctx.injector is injector


def test_di_facade_pure_helper() -> None:
    injector = Injector()
    di_ctx = di.use(injector)

    comp = di.pure(lambda: 3)
    result = di_ctx.run(comp)
    assert result.unwrap() == 3
