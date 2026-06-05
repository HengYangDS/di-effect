"""Tests for di_effect_tooling.repo.requirements.groups.optional."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.repo.requirements.groups.optional import OptionalRequirementConstraintsConfig
from di_effect_tooling.repo.requirements.groups.optional import OptionalRequirementGroupsConfig
from di_effect_tooling.repo.requirements.groups.optional import (
    load_optional_requirement_constraints_config,
)
from di_effect_tooling.repo.requirements.groups.optional import (
    load_optional_requirement_groups_config,
)

# ============================================================================
# Tests
# ============================================================================


def test_load_optional_requirement_groups_config_normalizes_sections(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'optional_requirements_groups': {
                        'profiles': {
                            'orchestration': ['airflow', 'dagster'],
                        },
                        'profile_roles': {
                            'orchestration': 'resolver lane for orchestration adapters',
                        },
                    }
                }
            }
        },
    )

    config = load_optional_requirement_groups_config(tmp_path)

    assert config == OptionalRequirementGroupsConfig(
        profiles={'orchestration': ('airflow', 'dagster')},
        profile_roles={'orchestration': 'resolver lane for orchestration adapters'},
    )


def test_load_optional_requirement_groups_config_requires_section(tmp_path: Path) -> None:
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'di_effect': {'name': 'repo'}}})

    with pytest.raises(TypeError, match='optional requirements groups section is missing'):
        load_optional_requirement_groups_config(tmp_path)


def test_load_optional_requirement_groups_config_rejects_invalid_profile_values(
    tmp_path: Path,
) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'optional_requirements_groups': {
                        'profiles': {'orchestration': 'airflow'},
                        'profile_roles': {'orchestration': 'resolver lane'},
                    }
                }
            }
        },
    )

    with pytest.raises(TypeError, match='profile values must be lists of strings'):
        load_optional_requirement_groups_config(tmp_path)


def test_load_optional_requirement_groups_config_requires_profile_roles(
    tmp_path: Path,
) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'optional_requirements_groups': {
                        'profiles': {'orchestration': ['airflow']},
                    }
                }
            }
        },
    )

    with pytest.raises(TypeError, match='profile_roles missing profiles: orchestration'):
        load_optional_requirement_groups_config(tmp_path)


def test_load_optional_requirement_groups_config_rejects_unknown_profile_roles(
    tmp_path: Path,
) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'optional_requirements_groups': {
                        'profiles': {'orchestration': ['airflow']},
                        'profile_roles': {
                            'orchestration': 'resolver lane',
                            'dataeng': 'stale role',
                        },
                    }
                }
            }
        },
    )

    with pytest.raises(TypeError, match='profile_roles unknown profiles: dataeng'):
        load_optional_requirement_groups_config(tmp_path)


def test_load_optional_requirement_constraints_config_returns_empty_when_missing(
    tmp_path: Path,
) -> None:
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'di_effect': {'name': 'repo'}}})

    config = load_optional_requirement_constraints_config(tmp_path)

    assert config == OptionalRequirementConstraintsConfig(pydantic=())


def test_load_optional_requirement_constraints_config_normalizes_values(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'optional_requirements_constraints': {
                        'pydantic': [' markdown-it-py<4 ', 'packaging>=26'],
                    }
                }
            }
        },
    )

    config = load_optional_requirement_constraints_config(tmp_path)

    assert config == OptionalRequirementConstraintsConfig(
        pydantic=('markdown-it-py<4', 'packaging>=26'),
    )


def test_load_optional_requirement_constraints_config_rejects_invalid_shape(
    tmp_path: Path,
) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'optional_requirements_constraints': {
                        'pydantic': 'markdown-it-py<4',
                    }
                }
            }
        },
    )

    with pytest.raises(
        TypeError,
        match='optional requirements constraints pydantic must be a list of strings',
    ):
        load_optional_requirement_constraints_config(tmp_path)
