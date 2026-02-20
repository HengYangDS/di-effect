"""Tests for ThreadSafeInjector."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.threading import ThreadSafeInjector

# ============================================================================
# Helpers
# ============================================================================


class Service:
    def __init__(self):
        self.value = 'ok'


# ============================================================================
# Tests
# ============================================================================


def test_thread_safe_injector_registers():
    injector = ThreadSafeInjector()
    injector.register(Service, Service)
    assert isinstance(injector.resolve(Service), Service)
    assert injector._scope._lock is not None


def test_thread_safe_injector_tenant_scope_alias():
    injector = ThreadSafeInjector()
    with injector.tenant_scope() as token:
        assert token is not None
