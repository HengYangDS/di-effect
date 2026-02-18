"""Tests for Registry."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.exceptions.contract import ContractError
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.registry import Registry
from di_effect_core.registry.builder import RegistryBuilder
from di_effect_core.registry.scope import Scope

# ============================================================================
# Helpers
# ============================================================================


class Service:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_register_and_get():
    registry = Registry()
    registry.register(TypeKey(Service), lambda: Service())
    reg = registry.get(TypeKey(Service))
    assert reg is not None
    assert reg.scope == Scope.SINGLETON


def test_override_registration():
    registry = Registry()
    registry.register(TypeKey(Service), lambda: Service())
    registry.register(TypeKey(Service), lambda: Service(), override=True)
    assert registry.has(TypeKey(Service))


def test_unregister_updates_version():
    registry = Registry()
    registry.register(TypeKey(Service), lambda: Service())
    version_before = registry.get_global_version()
    registry.unregister(TypeKey(Service))
    assert registry.get_global_version() > version_before


def test_register_without_override_raises():
    registry = Registry()
    registry.register(TypeKey(Service), lambda: Service())
    with pytest.raises(ValueError):
        registry.register(TypeKey(Service), lambda: Service())


def test_alias_resolution():
    registry = Registry()
    registry.register(TypeKey(Service), lambda: Service())
    registry.alias(NameKey('services.service'), TypeKey(Service))
    assert registry.get(NameKey('services.service')) is not None


def test_alias_errors_and_override():
    registry = Registry()
    alias_key = NameKey('service.alias')
    target_key = NameKey('service.target')

    with pytest.raises(ValueError):
        registry.alias(alias_key, alias_key)

    registry.alias(alias_key, target_key)
    with pytest.raises(ValueError):
        registry.alias(alias_key, NameKey('other.target'))

    registry.alias(alias_key, NameKey('other.target'), override=True)


def test_alias_cycle_detection():
    registry = Registry()
    key_a = NameKey('a')
    key_b = NameKey('b')
    registry.alias(key_a, key_b)
    registry.alias(key_b, key_a)
    with pytest.raises(ContractError):
        registry.resolve_alias(key_a)


def test_registry_alias_resolution_toggle_and_snapshot():
    registry = Registry()
    dep = TypeKey(Service)
    alias = NameKey('service.alias')
    registry.register(dep, lambda: Service())
    registry.alias(alias, dep)

    assert registry.get(alias, resolve_alias=False) is None
    assert registry.has(alias, resolve_alias=False) is False
    assert registry.get(alias, resolve_alias=True) is not None

    snapshot = registry.snapshot_versions()
    assert dep in snapshot
    assert alias in registry.all_keys()


def test_registry_unregister_missing_key_no_change():
    registry = Registry()
    before = registry.get_global_version()
    registry.unregister(TypeKey(Service))
    assert registry.get_global_version() == before


def test_registry_freeze_blocks_mutations():
    registry = Registry()
    registry.register(TypeKey(Service), lambda: Service())
    registry.freeze()
    with pytest.raises(ContractError):
        registry.register(TypeKey(Service), lambda: Service(), override=True)
    with pytest.raises(ContractError):
        registry.alias(NameKey('svc'), TypeKey(Service))
    with pytest.raises(ContractError):
        registry.unregister(TypeKey(Service))


def test_registry_builder_builds_registry():
    builder = RegistryBuilder()
    builder.register(TypeKey(Service), lambda: Service()).alias(NameKey('svc'), TypeKey(Service))
    registry = builder.build()
    assert registry.has(TypeKey(Service)) is True
    assert registry.resolve_alias(NameKey('svc')) == TypeKey(Service)


def test_registry_builder_freeze():
    builder = RegistryBuilder()
    builder.register(TypeKey(Service), lambda: Service())
    registry = builder.freeze()
    assert registry.is_frozen() is True
    with pytest.raises(ContractError):
        registry.register(TypeKey(Service), lambda: Service(), override=True)
