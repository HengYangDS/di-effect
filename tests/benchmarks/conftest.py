"""Shared fixtures and configuration for benchmarks.

This module provides pytest fixtures and utilities used across all benchmark tests.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_core.markers.injection import Inject

# ============================================================================
# Helpers
# ============================================================================

BENCHMARK_STORAGE = Path('var/benchmarks')


def pytest_configure(config) -> None:
    """Force benchmark storage under var/ to avoid root artifacts."""
    if not hasattr(config, 'option'):
        return
    storage = getattr(config.option, 'benchmark_storage', None)
    if not storage or storage in {'.benchmarks', 'benchmarks'}:
        config.option.benchmark_storage = str(BENCHMARK_STORAGE)
    BENCHMARK_STORAGE.mkdir(parents=True, exist_ok=True)


@pytest.fixture
def benchmark_iterations():
    """Standard iteration count for benchmarks.

    Returns:
        Default number of iterations for consistent benchmarking.
    """
    return 100


@pytest.fixture
def simple_services():
    """Create simple test services for benchmarking.

    Returns:
        Tuple of (ServiceA, ServiceB, ServiceC) classes.
    """

    class ServiceA:
        """Simple service with no dependencies."""

        def __init__(self):
            self.value = 'A'

    class ServiceB:
        """Service depending on ServiceA."""

        def __init__(self, a: Inject[ServiceA]):
            self.a = a
            self.value = 'B'

    class ServiceC:
        """Service depending on ServiceA and ServiceB."""

        def __init__(self, a: Inject[ServiceA], b: Inject[ServiceB]):
            self.a = a
            self.b = b
            self.value = 'C'

    return ServiceA, ServiceB, ServiceC
