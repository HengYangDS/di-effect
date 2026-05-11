"""Tests for injector provider factories."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.lazy import Lazy

# ============================================================================
# Private Helpers
# ============================================================================


class Config:
    pass


class Service:
    def __init__(self, config: Config) -> None:
        self.config = config


class Cache:
    pass


class CachedService:
    def __init__(self, cache: Lazy[Cache]) -> None:
        self.cache = cache


def provide_service(config: Inject[Config]) -> Service:
    return Service(config)


def provide_cached_service(cache: Inject[Lazy[Cache]]) -> CachedService:
    return CachedService(cache)


# ============================================================================
# Tests
# ============================================================================


def test_register_factory_injects_dependencies() -> None:
    injector = Injector()
    injector.register(Config)
    injector.register(Service, factory=provide_service)

    instance = injector.resolve(Service)
    assert isinstance(instance, Service)
    assert instance.config is injector.resolve(Config)


def test_register_factory_injects_lazy_dependencies() -> None:
    injector = Injector()
    injector.register(Cache)
    injector.register(CachedService, factory=provide_cached_service)

    instance = injector.resolve(CachedService)
    assert isinstance(instance.cache, Lazy)
    assert instance.cache.get() is injector.resolve(Cache)
