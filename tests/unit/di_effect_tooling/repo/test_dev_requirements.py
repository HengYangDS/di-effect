"""Tests for di_effect_tooling.repo.requirements.groups.dev."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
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
                            "build>=1.5.0; python_version >= '3.9'",
                        ]
                    }
                }
            }
        },
    )

    requirements = collect_dev_requirements(tmp_path)

    assert requirements == ['pytest>=8', "build>=1.5.0; python_version >= '3.9'"]


def test_collect_dev_requirements_flattens_base_and_markers(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'dev_requirements': {
                        'base': ['pytest>=8'],
                        'markers': {
                            "python_version >= '3.9'": ['build>=1.5.0', 'ruff==0.15.1'],
                        },
                    }
                }
            }
        },
    )

    requirements = collect_dev_requirements(tmp_path)

    assert requirements == [
        'pytest>=8',
        "build>=1.5.0; python_version >= '3.9'",
        "ruff==0.15.1; python_version >= '3.9'",
    ]


def test_collect_dev_requirements_requires_valid_section(tmp_path: Path) -> None:
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'di_effect': {'name': 'repo'}}})

    with pytest.raises(TypeError, match='pyproject.toml dev requirements section is missing'):
        collect_dev_requirements(tmp_path)


def test_iter_dev_requirements_rejects_inline_markers_in_marker_groups() -> None:
    config = DevRequirementsConfig(
        base=(),
        markers={"python_version >= '3.9'": ("build>=1.5.0; python_version >= '3.8'",)},
    )

    with pytest.raises(ValueError, match='should not include markers'):
        list(iter_dev_requirements(config))


def test_repo_dev_requirements_include_tomli_w_without_repository_python_upper_bound() -> None:
    requirements = collect_dev_requirements(Path.cwd())

    assert any(requirement.startswith('tomli-w>=1.2.0;') for requirement in requirements)
    assert not any(
        "python_version >= '3.12' and python_version < '3.15'" in requirement
        for requirement in requirements
    )


def test_repo_dev_requirements_do_not_impose_the_repository_python315_ceiling() -> None:
    requirements = collect_dev_requirements(Path.cwd())

    assert (
        "docformatter==1.7.8; python_version >= '3.12' and python_version < '3.14'" in requirements
    )
    assert not any("python_version < '3.15'" in requirement for requirement in requirements)


def test_repo_dev_lock_keeps_docformatter_out_of_python314() -> None:
    lock_text = (Path.cwd() / '.config/requirements/requirements-dev.lock').read_text(
        encoding='utf-8'
    )

    assert "docformatter==1.7.8 ; python_full_version < '3.14'" in lock_text
    assert "docformatter==1.7.8 ; python_full_version < '3.15'" not in lock_text
    assert 'untokenize==' not in lock_text


def test_repo_dev_requirements_use_python312_duckdb_floor() -> None:
    requirements = (Path.cwd() / '.config/requirements/requirements-dev.txt').read_text(
        encoding='utf-8'
    )
    adapters_pyproject = load_toml_mapping(
        Path.cwd() / 'packages/di-effect-adapters/pyproject.toml',
        encoding='utf-8',
    )
    package_dependencies = adapters_pyproject['project']['dependencies']
    expected = next(
        dependency for dependency in package_dependencies if dependency.startswith('duckdb>=')
    )

    assert expected in requirements
    assert 'duckdb>=0.9.0,<1.' not in requirements
