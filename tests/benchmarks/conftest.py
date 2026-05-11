"""Shared fixtures and configuration for benchmarks.

This module provides pytest fixtures and utilities used across all benchmark tests.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_core.markers.injection import Inject
from di_effect_tooling.repo.paths.strings import normalize_repo_path

# ============================================================================
# Test Data
# ============================================================================

BENCHMARK_STORAGE = Path('var/benchmarks')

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
            self.value = 'A'

    class ServiceB:
        """Service depending on ServiceA."""

        def __init__(self, a: Inject[ServiceA]) -> None:
            self.a = a
            self.value = 'B'

    class ServiceC:
        """Service depending on ServiceA and ServiceB."""

        def __init__(self, a: Inject[ServiceA], b: Inject[ServiceB]) -> None:
            self.a = a
            self.b = b
            self.value = 'C'

    return ServiceA, ServiceB, ServiceC


# ============================================================================
# Private Helpers
# ============================================================================


def pytest_configure(config: object) -> None:
    """Force benchmark storage under var/ to avoid root artifacts."""
    if not hasattr(config, 'option'):
        return

    # Get current storage setting (may be URI like "file://./var/benchmarks")
    storage = getattr(config.option, 'benchmark_storage', None)

    # Check if it's a problematic root location
    # Handle both plain paths and file:// URIs
    is_root_location = False
    if storage:
        storage_str = str(storage)
        # Strip file:// prefix if present
        if storage_str.startswith('file://'):
            storage_path = normalize_repo_path(storage_str[7:])
        else:
            storage_path = normalize_repo_path(storage_str)

        # Check if it's .benchmarks or benchmarks in root
        if storage_path in {'.benchmarks', 'benchmarks'}:
            is_root_location = True
    else:
        is_root_location = True

    # Force to var/benchmarks if needed
    if is_root_location:
        config.option.benchmark_storage = f'file://./{BENCHMARK_STORAGE}'

    BENCHMARK_STORAGE.mkdir(parents=True, exist_ok=True)
