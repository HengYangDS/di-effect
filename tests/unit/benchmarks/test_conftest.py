"""Tests for benchmark pytest configuration."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================

module = importlib.import_module('tests.benchmarks.conftest')

# ============================================================================
# Private Helpers
# ============================================================================


def _config(storage: str | None) -> object:
    return TestNamespace(option=TestNamespace(benchmark_storage=storage))


# ============================================================================
# Tests
# ============================================================================


def test_pytest_configure_rewrites_dot_prefixed_root_benchmark_storage(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    config = _config('file://./.benchmarks')

    module.pytest_configure(config)

    assert config.option.benchmark_storage == 'file://./var/benchmarks'
    assert (tmp_path / 'var' / 'benchmarks').is_dir()


def test_pytest_configure_keeps_canonical_var_benchmark_storage(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    config = _config('file://./var/benchmarks')

    module.pytest_configure(config)

    assert config.option.benchmark_storage == 'file://./var/benchmarks'
    assert (tmp_path / 'var' / 'benchmarks').is_dir()
