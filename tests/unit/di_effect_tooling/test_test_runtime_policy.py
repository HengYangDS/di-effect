"""Tests for di_effect_tooling.repo.test_runtime_policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from di_effect_tooling.repo.test_runtime_policy import TestRuntimePolicy
from di_effect_tooling.repo.test_runtime_policy import load_test_runtime_policy

# ============================================================================
# Tests
# ============================================================================


def test_load_test_runtime_policy_normalizes_runtime_surfaces(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'pytest': {'ini_options': {'addopts': '-q --cov=di_effect_core'}},
                'coverage': {
                    'run': {'source': ['di_effect_core', 'di_effect_stdlib']},
                    'report': {'fail_under': 95, 'precision': 2},
                },
            }
        },
    )

    policy = load_test_runtime_policy(tmp_path)

    assert policy == TestRuntimePolicy(
        pytest_addopts='-q --cov=di_effect_core',
        coverage_sources=('di_effect_core', 'di_effect_stdlib'),
        coverage_fail_under=95.0,
        coverage_precision=2,
    )


def test_load_test_runtime_policy_returns_empty_values_when_missing(tmp_path: Path) -> None:
    policy = load_test_runtime_policy(tmp_path)

    assert policy == TestRuntimePolicy(
        pytest_addopts=None,
        coverage_sources=(),
        coverage_fail_under=None,
        coverage_precision=None,
    )


def test_load_test_runtime_policy_ignores_invalid_shapes(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'pytest': {'ini_options': 'bad'},
                'coverage': {
                    'run': {'source': 'bad'},
                    'report': {'fail_under': '95', 'precision': '2'},
                },
            }
        },
    )

    policy = load_test_runtime_policy(tmp_path)

    assert policy == TestRuntimePolicy(
        pytest_addopts=None,
        coverage_sources=(),
        coverage_fail_under=None,
        coverage_precision=None,
    )
