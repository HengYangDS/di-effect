"""Shared fixtures and configuration for benchmarks.

This module provides pytest fixtures and utilities used across all benchmark tests.
"""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.markers.injection import Inject

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def benchmark_iterations() -> int:
    """Return the standard iteration count for consistent benchmarking."""
    return 100


@pytest.fixture
def simple_services() -> object:
    """Create simple service classes for dependency-resolution benchmarks."""

    class ServiceA:
        """Simple service with no dependencies."""

        def __init__(self) -> None:
            self.value = "A"

    class ServiceB:
        """Service depending on ServiceA."""

        def __init__(self, a: Inject[ServiceA]) -> None:
            self.a = a
            self.value = "B"

    class ServiceC:
        """Service depending on ServiceA and ServiceB."""

        def __init__(self, a: Inject[ServiceA], b: Inject[ServiceB]) -> None:
            self.a = a
            self.b = b
            self.value = "C"

    return ServiceA, ServiceB, ServiceC
