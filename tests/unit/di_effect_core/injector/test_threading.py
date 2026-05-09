"""Tests for ThreadSafeInjector."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.variants.threading import ThreadSafeInjector

# ============================================================================
# Private Helpers
# ============================================================================


class Service:
    def __init__(self) -> None:
        self.value = 'ok'


# ============================================================================
# Tests
# ============================================================================


def test_thread_safe_injector_registers() -> None:
    injector = ThreadSafeInjector()
    injector.register(Service, Service)
    assert isinstance(injector.resolve(Service), Service)
    assert injector._scope._lock is not None


def test_thread_safe_injector_session_scope() -> None:
    injector = ThreadSafeInjector()
    with injector.session_scope() as token:
        assert token is not None
