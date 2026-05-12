"""Tests for di_effect_tooling.repo.requirements.groups.dev."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.repo.requirements.groups.dev import DevRequirementsConfig
from di_effect_tooling.repo.requirements.groups.dev import collect_dev_requirements
from di_effect_tooling.repo.requirements.groups.dev import iter_dev_requirements
from di_effect_tooling.repo.requirements.groups.dev import load_dev_requirements_config

# ============================================================================
# Tests
# ============================================================================


def test_load_dev_requirements_config_normalizes_base_and_markers(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'dev_requirements': {
                        'base': ['pytest>=8'],
                        'markers': {
                            "python_version >= '3.10'": ['ruff==0.15.1'],
                        },
                    }
                }
            }
        },
    )

    config = load_dev_requirements_config(tmp_path)

    assert config == DevRequirementsConfig(
        base=('pytest>=8',),
        markers={"python_version >= '3.10'": ('ruff==0.15.1',)},
    )


def test_collect_dev_requirements_supports_flat_requirements_list(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'dev_requirements': {
                        'requirements': [
                            'pytest>=8',
                            "build>=1.2; python_version >= '3.9'",
                        ]
                    }
                }
            }
        },
    )

    requirements = collect_dev_requirements(tmp_path)

    assert requirements == ['pytest>=8', "build>=1.2; python_version >= '3.9'"]


def test_collect_dev_requirements_flattens_base_and_markers(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'dev_requirements': {
                        'base': ['pytest>=8'],
                        'markers': {
                            "python_version >= '3.9'": ['build>=1.2', 'ruff==0.15.1'],
                        },
                    }
                }
            }
        },
    )

    requirements = collect_dev_requirements(tmp_path)

    assert requirements == [
        'pytest>=8',
        "build>=1.2; python_version >= '3.9'",
        "ruff==0.15.1; python_version >= '3.9'",
    ]


def test_collect_dev_requirements_requires_valid_section(tmp_path: Path) -> None:
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'di_effect': {'name': 'repo'}}})

    with pytest.raises(TypeError, match='pyproject.toml dev requirements section is missing'):
        collect_dev_requirements(tmp_path)


def test_iter_dev_requirements_rejects_inline_markers_in_marker_groups() -> None:
    config = DevRequirementsConfig(
        base=(),
        markers={"python_version >= '3.9'": ("build>=1.2; python_version >= '3.8'",)},
    )

    with pytest.raises(ValueError, match='should not include markers'):
        list(iter_dev_requirements(config))


def test_repo_dev_requirements_include_tomli_w_for_toml_writing() -> None:
    requirements = collect_dev_requirements(Path.cwd())

    assert "tomli-w>=0.4,<0.5; python_version < '3.7'" in requirements
    assert "tomli-w>=1.0,<1.1; python_version >= '3.7' and python_version < '3.9'" in requirements
    assert "tomli-w>=1.2.0; python_version >= '3.9'" in requirements


def test_repo_dev_requirements_bound_duckdb_for_legacy_python_wheels() -> None:
    requirements = (Path.cwd() / '.config/requirements/requirements-dev.txt').read_text(
        encoding='utf-8'
    )

    assert "duckdb>=0.9.0,<1.3; python_version >= '3.7' and python_version < '3.8'" in requirements
    assert "duckdb>=0.9.0,<1.4; python_version >= '3.8' and python_version < '3.9'" in requirements
    assert "duckdb>=0.9.0,<1.5; python_version >= '3.9' and python_version < '3.10'" in requirements
