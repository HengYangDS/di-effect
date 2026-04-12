"""Tests for di_effect_tooling.packaging.project_dependencies."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.packaging.project_dependencies import collect_project_requirements
from di_effect_tooling.packaging.project_dependencies import extract_project_dependencies
from di_effect_tooling.packaging.project_dependencies import extract_project_optional_dependencies

# ============================================================================
# Tests
# ============================================================================


def test_extract_project_dependencies_returns_validated_dependencies() -> None:
    project = {
        'dependencies': ['requests>=2', 'urllib3>=2'],
    }

    assert extract_project_dependencies(project, source_label='packages/demo/pyproject.toml') == [
        'requests>=2',
        'urllib3>=2',
    ]


def test_extract_project_dependencies_raises_for_invalid_shape() -> None:
    project = {
        'dependencies': 'requests>=2',
    }

    with pytest.raises(TypeError, match=r'Invalid dependencies in packages/demo/pyproject\.toml'):
        extract_project_dependencies(project, source_label='packages/demo/pyproject.toml')


def test_extract_project_optional_dependencies_returns_validated_groups() -> None:
    project = {
        'optional-dependencies': {
            'all': ['demo[redis]'],
            'redis': ['redis>=5'],
            'empty': None,
        },
    }

    assert extract_project_optional_dependencies(
        project,
        source_label='packages/demo/pyproject.toml',
    ) == {
        'all': ['demo[redis]'],
        'redis': ['redis>=5'],
        'empty': [],
    }


def test_extract_project_optional_dependencies_raises_for_invalid_shape() -> None:
    project = {
        'optional-dependencies': {
            'redis': 'redis>=5',
        },
    }

    with pytest.raises(
        TypeError,
        match=r'Invalid optional dependency list in packages/demo/pyproject\.toml',
    ):
        extract_project_optional_dependencies(project, source_label='packages/demo/pyproject.toml')


def test_collect_project_requirements_can_include_optional_groups() -> None:
    project = {
        'dependencies': ['requests>=2'],
        'optional-dependencies': {
            'redis': ['redis>=5'],
            'postgres': ['psycopg>=3'],
        },
    }

    assert collect_project_requirements(
        project,
        source_label='packages/demo/pyproject.toml',
        include_optional=True,
    ) == ['requests>=2', 'redis>=5', 'psycopg>=3']
