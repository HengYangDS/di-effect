"""Tests for resource limit enforcement.

Responsibility: Verify that resource limits are properly enforced.
Usage: Run as part of unit test suite.
Boundary: Tests core resource limit behavior only.
"""

# ============================================================================
# Imports
# ============================================================================

import attrs
import pytest

from di_effect_core.constants import MAX_DEPENDENCY_GRAPH_SIZE
from di_effect_core.constants import MAX_SINGLETON_CACHE_SIZE
from di_effect_core.exceptions.base import Error
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.runtime.capacity import CacheSizeExceededError
from di_effect_core.exceptions.runtime.capacity import GraphSizeExceededError
from di_effect_core.exceptions.runtime.depth import ResolutionDepthExceededError
from di_effect_core.exceptions.runtime.limit import ResourceLimitError
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.keys.core import TypeKey
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Fakes
# ============================================================================


class DummyService:
    """Minimal service for testing."""

    def __init__(self) -> None:
        self.value = 42


# ============================================================================
# Private Helpers
# ============================================================================


def create_dummy_service() -> DummyService:
    return DummyService()


def make_type_key(index: int) -> TypeKey:
    """Create a unique TypeKey for testing."""
    # Create unique type-like keys
    return TypeKey(f"Service{index}")


# ============================================================================
# Tests
# ============================================================================


def test_graph_size_limit_enforcement() -> None:
    """Verify MAX_DEPENDENCY_GRAPH_SIZE is enforced when adding edges."""
    graph = DependencyGraph()

    # Add nodes up to the limit (each edge adds 2 nodes, but they share the root)
    # We need exactly MAX_DEPENDENCY_GRAPH_SIZE nodes
    for i in range(MAX_DEPENDENCY_GRAPH_SIZE // 2):
        key1 = make_type_key(i * 2)
        key2 = make_type_key(i * 2 + 1)
        graph = graph.add_edge(key1, key2)

    # Verify we're at or near the limit
    current_size = len(graph._nodes)
    assert current_size <= MAX_DEPENDENCY_GRAPH_SIZE

    # Add edges until we hit the limit
    i = MAX_DEPENDENCY_GRAPH_SIZE // 2
    while len(graph._nodes) < MAX_DEPENDENCY_GRAPH_SIZE:
        key1 = make_type_key(i * 2)
        key2 = make_type_key(i * 2 + 1)
        graph = graph.add_edge(key1, key2)
        i += 1

    # Now we're at the limit - adding one more edge with new nodes should raise
    new_key1 = make_type_key(MAX_DEPENDENCY_GRAPH_SIZE + 100)
    new_key2 = make_type_key(MAX_DEPENDENCY_GRAPH_SIZE + 101)

    with pytest.raises(GraphSizeExceededError) as exc_info:
        graph = graph.add_edge(new_key1, new_key2)

    assert exc_info.value.limit == MAX_DEPENDENCY_GRAPH_SIZE
    assert "exceeds limit" in str(exc_info.value)


def test_graph_size_limit_allows_duplicate_edges() -> None:
    """Verify adding duplicate edges does not count against the limit."""
    graph = DependencyGraph()

    key1 = make_type_key(1)
    key2 = make_type_key(2)

    # Add the same edge multiple times
    for _ in range(100):
        graph = graph.add_edge(key1, key2)

    # Should only count as 2 nodes
    assert len(graph._nodes) == 2


def test_singleton_cache_size_limit_enforcement() -> None:
    """Verify MAX_SINGLETON_CACHE_SIZE is enforced when caching singletons."""
    scope_manager = ScopeManager(version_id=1, lock=None)

    # Fill cache up to limit - 1
    for i in range(MAX_SINGLETON_CACHE_SIZE):
        key = make_type_key(i)
        instance = DummyService()

        def create_instance(inst: object = instance) -> object:
            return inst

        scope_manager._get_or_create_singleton(key, create_instance)

    # Verify cache is at the limit
    assert len(scope_manager._singletons) == MAX_SINGLETON_CACHE_SIZE

    # Adding one more should raise
    overflow_key = make_type_key(MAX_SINGLETON_CACHE_SIZE)
    with pytest.raises(CacheSizeExceededError) as exc_info:
        scope_manager._get_or_create_singleton(overflow_key, create_dummy_service)

    assert exc_info.value.cache_size == MAX_SINGLETON_CACHE_SIZE + 1
    assert exc_info.value.limit == MAX_SINGLETON_CACHE_SIZE
    assert "exceeds limit" in str(exc_info.value)


def test_singleton_cache_allows_repeated_access() -> None:
    """Verify accessing existing singletons does not count against the limit."""
    scope_manager = ScopeManager(version_id=1, lock=None)

    key = make_type_key(1)
    original_instance = DummyService()

    # First access creates the singleton
    def create_original_instance() -> object:
        return original_instance

    instance1 = scope_manager._get_or_create_singleton(key, create_original_instance)

    # Repeated accesses return the same instance
    for _ in range(100):
        instance = scope_manager._get_or_create_singleton(key, create_dummy_service)
        assert instance is instance1

    # Cache should still only have one entry
    assert len(scope_manager._singletons) == 1


def test_singleton_cache_limit_can_be_disabled() -> None:
    """Verify singleton cache limit can be disabled."""
    scope_manager = ScopeManager(version_id=1, lock=None, max_singletons=None)

    for i in range(25):
        key = make_type_key(i)
        instance = DummyService()

        def create_instance(inst: object = instance) -> object:
            return inst

        scope_manager._get_or_create_singleton(key, create_instance)

    assert len(scope_manager._singletons) == 25


@pytest.mark.asyncio
async def test_singleton_cache_size_limit_enforcement_async() -> None:
    """Verify MAX_SINGLETON_CACHE_SIZE is enforced in async path."""
    scope_manager = ScopeManager(version_id=1, lock=None)

    # Fill cache up to limit
    for i in range(MAX_SINGLETON_CACHE_SIZE):
        key = make_type_key(i)
        instance = DummyService()

        async def create_async(inst: object = instance) -> object:
            return inst

        await scope_manager._get_or_create_singleton_async(key, create_async)

    # Verify cache is at the limit
    assert len(scope_manager._singletons) == MAX_SINGLETON_CACHE_SIZE

    # Adding one more should raise
    overflow_key = make_type_key(MAX_SINGLETON_CACHE_SIZE)

    async def create_overflow() -> object:
        return DummyService()

    with pytest.raises(CacheSizeExceededError) as exc_info:
        await scope_manager._get_or_create_singleton_async(overflow_key, create_overflow)

    assert exc_info.value.cache_size == MAX_SINGLETON_CACHE_SIZE + 1
    assert exc_info.value.limit == MAX_SINGLETON_CACHE_SIZE


def test_resource_limit_error_attributes() -> None:
    """Verify resource limit exception classes have correct attributes."""
    # GraphSizeExceededError
    graph_err = GraphSizeExceededError(graph_size=15000, limit=10000)
    assert graph_err.graph_size == 15000
    assert graph_err.limit == 10000
    assert graph_err.limit_name == "max_graph_size"
    assert graph_err.limit_value == 10000
    assert graph_err.actual_value == 15000

    # CacheSizeExceededError
    cache_err = CacheSizeExceededError(cache_size=12000, limit=10000)
    assert cache_err.cache_size == 12000
    assert cache_err.limit == 10000
    assert cache_err.limit_name == "max_singletons"
    assert cache_err.limit_value == 10000
    assert cache_err.actual_value == 12000


def test_resource_limits_hold_only_the_enforced_limits() -> None:
    enforced = {"max_graph_size", "max_resolution_depth", "max_singletons"}
    assert set(attrs.fields_dict(ResourceLimits)) == enforced
    data = DIConfig().to_dict()
    assert set(data["limits"]) == enforced
    assert not {"resolution_timeout_ms", "factory_timeout_ms"} & set(data)


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (ResolutionDepthExceededError(3, 2), "DI-LIMIT-001"),
        (GraphSizeExceededError(graph_size=3, limit=2), "DI-LIMIT-002"),
        (CacheSizeExceededError(cache_size=3, limit=2), "DI-LIMIT-003"),
    ],
)
def test_limit_errors_share_one_public_category_with_codes_of_their_own(
    error: ResourceLimitError, code: str
) -> None:
    assert type(error).__mro__[1:3] == (ResourceLimitError, Error)
    assert not isinstance(error, ContractError)
    assert error.code == code


def test_limit_error_context_is_bounded_like_every_error() -> None:
    error = ResolutionDepthExceededError(3, 2, resolution_path=["a"])
    widened = error.with_context(**{f"k{i}": i for i in range(20)})
    assert len(widened.context.to_dict()) == 8
    assert type(widened) is ResolutionDepthExceededError
    assert (widened.depth, widened.limit, widened.limit_name) == (3, 2, "max_resolution_depth")
    direct = ResourceLimitError(
        "m", limit_name="x", limit_value=1, actual_value=2, context={f"k{i}": i for i in range(20)}
    )
    assert len(direct.context.to_dict()) == 8


def test_resolution_depth_limit_with_mocked_stack() -> None:
    """Verify max_resolution_depth is checked during resolution."""
    from di_effect_core.injector.resolve_ops.resolve import resolve_registered
    from di_effect_core.keys.core import TypeKey
    from di_effect_core.registry.registration import Registration
    from di_effect_core.registry.scope import Scope

    # Create a mock injector context
    class MockInjectorContext:
        def __init__(self) -> None:
            self.hooks = MockHooks()
            self._scope = MockScope()
            self._config = DIConfig(limits=ResourceLimits(max_resolution_depth=2))

    class MockHooks:
        def has_listeners(self) -> bool:
            return False

    class MockScope:
        def get_instance(self, key: object, reg: object, create_instance: object) -> object:
            return create_instance()

    # Create a fake deep stack (just past the limit)
    deep_stack = tuple(TypeKey(type(f"FakeService{i}", (), {})) for i in range(2))

    # Create the final service to resolve
    class FinalService:
        pass

    def create_final_service() -> object:
        return FinalService()

    key = TypeKey(FinalService)
    reg = Registration(factory=create_final_service, scope=Scope.TRANSIENT, version=1)
    injector = MockInjectorContext()

    # This should raise because stack is already at limit
    with pytest.raises(ResolutionDepthExceededError) as exc_info:
        resolve_registered(injector, key, reg, stack=deep_stack)

    assert exc_info.value.depth == 3  # deep_stack + current key
    assert exc_info.value.limit == 2
    assert "exceeds limit" in str(exc_info.value)
