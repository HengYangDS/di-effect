"""Tests for async factory registration guards."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.injector.variants.core import Injector

# ============================================================================
# Private Helpers
# ============================================================================


class Foo:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_sync_injector_rejects_async_factory() -> None:
    async def factory() -> Foo:
        return Foo()

    injector = Injector()
    with pytest.raises(ContractError):
        injector.register(Foo, factory=factory)


@pytest.mark.asyncio
async def test_async_injector_accepts_async_factory() -> None:
    async def factory() -> Foo:
        return Foo()

    injector = AsyncInjector()
    injector.register(Foo, factory=factory)
    instance = await injector.resolve(Foo)
    assert isinstance(instance, Foo)
