"""Tests for Lazy."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

from di_effect_core.exceptions.contract import ContractError
from di_effect_core.keys.core import TypeKey
from di_effect_core.runtime.lazy import Lazy

# ============================================================================
# Helpers
# ============================================================================


class Service:
    def __init__(self):
        self.value = 3

    def add(self, x):
        return self.value + x


# ============================================================================
# Tests
# ============================================================================


def test_lazy_get_and_attr():
    created = []

    def factory():
        created.append(True)
        return Service()

    lazy = Lazy(TypeKey(Service), factory)
    assert lazy.get().value == 3
    assert lazy.add(2) == 5
    assert lazy.add(1) == 4
    assert len(created) == 1


@pytest.mark.asyncio
async def test_lazy_async_resolution_paths():
    created = []

    async def factory():
        await asyncio.sleep(0.01)
        created.append(True)
        return Service()

    lazy = Lazy(TypeKey(Service), factory, is_async=True)
    assert 'unresolved' in repr(lazy)
    with pytest.raises(ContractError):
        lazy.get()
    with pytest.raises(ContractError):
        _ = lazy.value

    task_factory = asyncio.create_task if hasattr(asyncio, 'create_task') else asyncio.ensure_future
    task = task_factory(lazy.aget())
    await asyncio.sleep(0)
    second = await lazy.aget()
    first = await task
    assert first is second
    assert first.value == 3
    assert lazy.value == 3
    assert 'unresolved' not in repr(lazy)

    assert await lazy.aget() is first
    assert created


@pytest.mark.asyncio
async def test_lazy_aget_with_non_awaitable():
    lazy = Lazy(TypeKey(Service), lambda: Service(), is_async=True)
    instance = await lazy.aget()
    assert instance.value == 3
