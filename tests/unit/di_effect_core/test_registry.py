"""Tests for Registry."""

# ============================================================================
# Imports
# ============================================================================

import gc
import weakref

import pytest

from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.builder import RegistryBuilder
from di_effect_core.registry.core import Registry
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Private Helpers
# ============================================================================


class Service:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_register_and_get() -> None:
    registry = Registry()
    registry.register(TypeKey(Service), Service)
    reg = registry.get(TypeKey(Service))
    assert reg is not None
    assert reg.scope == Scope.SINGLETON


def test_override_registration() -> None:
    registry = Registry()
    registry.register(TypeKey(Service), Service)
    registry.register(TypeKey(Service), Service, override=True)
    assert registry.has(TypeKey(Service))


def test_unregister_updates_version() -> None:
    registry = Registry()
    registry.register(TypeKey(Service), Service)
    version_before = registry.get_global_version()
    registry.unregister(TypeKey(Service))
    assert registry.get_global_version() > version_before


def test_register_without_override_raises() -> None:
    registry = Registry()
    registry.register(TypeKey(Service), Service)
    with pytest.raises(ValueError):
        registry.register(TypeKey(Service), Service)


def test_alias_resolution() -> None:
    registry = Registry()
    registry.register(TypeKey(Service), Service)
    registry.alias(NameKey("services.service"), TypeKey(Service))
    assert registry.get(NameKey("services.service")) is not None


def test_alias_errors_and_override() -> None:
    registry = Registry()
    alias_key = NameKey("service.alias")
    target_key = NameKey("service.target")

    with pytest.raises(ValueError):
        registry.alias(alias_key, alias_key)

    registry.alias(alias_key, target_key)
    with pytest.raises(ValueError):
        registry.alias(alias_key, NameKey("other.target"))

    registry.alias(alias_key, NameKey("other.target"), override=True)


def test_alias_cycle_detection() -> None:
    registry = Registry()
    key_a = NameKey("a")
    key_b = NameKey("b")
    registry.alias(key_a, key_b)
    registry.alias(key_b, key_a)
    with pytest.raises(ContractError):
        registry.resolve_alias(key_a)


def test_registry_alias_resolution_toggle_and_snapshot() -> None:
    registry = Registry()
    dep = TypeKey(Service)
    alias = NameKey("service.alias")
    registry.register(dep, Service)
    registry.alias(alias, dep)

    assert registry.get(alias, resolve_alias=False) is None
    assert registry.has(alias, resolve_alias=False) is False
    assert registry.get(alias, resolve_alias=True) is not None

    snapshot = registry.snapshot_versions()
    assert dep in snapshot
    assert alias in registry.all_keys()


def test_registry_unregister_missing_key_no_change() -> None:
    registry = Registry()
    before = registry.get_global_version()
    registry.unregister(TypeKey(Service))
    assert registry.get_global_version() == before


def test_registry_freeze_blocks_mutations() -> None:
    registry = Registry()
    registry.register(TypeKey(Service), Service)
    registry.freeze()
    with pytest.raises(ContractError):
        registry.register(TypeKey(Service), Service, override=True)
    with pytest.raises(ContractError):
        registry.alias(NameKey("svc"), TypeKey(Service))
    with pytest.raises(ContractError):
        registry.unregister(TypeKey(Service))


def test_registry_builder_builds_registry() -> None:
    builder = RegistryBuilder()
    builder.register(TypeKey(Service), Service).alias(NameKey("svc"), TypeKey(Service))
    registry = builder.build()
    assert registry.has(TypeKey(Service)) is True
    assert registry.resolve_alias(NameKey("svc")) == TypeKey(Service)


def test_registry_builder_freeze() -> None:
    builder = RegistryBuilder()
    builder.register(TypeKey(Service), Service)
    registry = builder.freeze()
    assert registry.is_frozen() is True
    with pytest.raises(ContractError):
        registry.register(TypeKey(Service), Service, override=True)


def test_registry_versions_keep_default_window_and_release_after_100_generations() -> None:
    registry = Registry()
    key, alias = TypeKey(Service), NameKey("service.alias")
    registry.register(key, Service)
    registry.alias(alias, key)
    scope = ScopeManager(registry.get_global_version(), registry=registry)
    original = scope.registry_version
    assert original is not None
    original_ref = weakref.ref(original)
    original_version = original.version
    original_registration = original.get(key)
    assert original_registration is not None
    cached = scope.get_instance(key, original_registration, original_registration.factory)
    del original
    released_generations = []
    for generation in range(100):
        registry.register(key, lambda generation=generation: generation, override=True)
        current = registry.get_global_version()
        consumer = ScopeManager(current, registry=registry)
        fresh = registry.snapshot().get(key)
        assert fresh is not None
        assert consumer.get_instance(key, fresh, fresh.factory) == generation
        released_generations.append(weakref.ref(consumer.registry_version))
        consumer.release()
        del fresh
        assert registry.retained_versions == tuple(sorted({original_version, current - 1, current}))
        snapshot = scope.registry_version
        assert snapshot is not None
        registration = snapshot.get(alias)
        assert registration is not None
        assert registration.factory is Service
        del snapshot, registration
        assert scope.get_instance(key, original_registration, Service) is cached
    del original_registration
    scope.release()
    registry.release_version()
    gc.collect()
    assert original_ref() is None
    assert sum(reference() is not None for reference in released_generations) == 1
    assert registry.retained_versions == (registry.get_global_version(),)


def test_registry_released_version_refuses_new_binding_without_mutating_current() -> None:
    registry = Registry()
    registry.register(TypeKey(Service), Service)
    old_version = registry.get_global_version()
    registry.register(TypeKey(Service), Service, override=True)
    registry.release_version(old_version)
    with pytest.raises(ContractError, match="no longer retained"):
        registry.snapshot(old_version)
    current = registry.snapshot()
    registration = current.get(TypeKey(Service))
    assert registration is not None
    assert registration.factory is Service
    registry.freeze()
    registry.release_version()
    assert registry.snapshot() is current


def test_registry_retention_policy_bounds_age_and_generations() -> None:
    from di_effect_core.registry.versions import RetentionPolicy

    now = [0.0]
    registry = Registry(
        retention_policy=RetentionPolicy(max_generations=3, ttl_seconds=5), clock=lambda: now[0]
    )
    key = TypeKey(Service)
    for _ in range(4):
        registry.register(key, Service, override=True)
    assert registry.retained_versions == (2, 3, 4)
    current = registry.snapshot()
    now[0] = 6
    assert registry.retained_versions == (4,)
    assert registry.snapshot() is current


@pytest.mark.parametrize(
    ("generations", "error"),
    [(0, ValueError), (-1, ValueError), (True, TypeError), (2.5, TypeError)],
)
def test_registry_retention_refuses_invalid_generation_bounds(
    generations: int, error: type[Exception]
) -> None:
    from di_effect_core.registry.versions import RetentionPolicy

    with pytest.raises(error, match="max_generations"):
        RetentionPolicy(max_generations=generations)


@pytest.mark.parametrize(
    ("ttl", "error"),
    [
        (0, ValueError),
        (-1, ValueError),
        (float("nan"), ValueError),
        (float("inf"), ValueError),
        (True, TypeError),
        ("5", TypeError),
    ],
)
def test_registry_retention_refuses_invalid_time_bounds(ttl: float, error: type[Exception]) -> None:
    from di_effect_core.registry.versions import RetentionPolicy

    with pytest.raises(error, match="ttl_seconds"):
        RetentionPolicy(ttl_seconds=ttl)
