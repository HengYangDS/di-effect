"""Tests for di_effect_tooling.python.policy helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.python.policy import get_python_default
from di_effect_tooling.python.policy import load_python_config
from di_effect_tooling.python.policy import parse_python_major_minor
from di_effect_tooling.python.policy import require_python_config_value
from di_effect_tooling.python.policy import require_python_config_version

# ============================================================================
# Tests
# ============================================================================


def test_load_python_config_returns_stripped_values(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'di_effect': {'python': {'default': ' 3.12 ', 'ruff': '3.8'}}}},
    )

    config = load_python_config(tmp_path)

    assert config == {'default': '3.12', 'ruff': '3.8'}


def test_load_python_config_requires_python_section(tmp_path: Path) -> None:
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'di_effect': {'name': 'repo'}}})

    with pytest.raises(TypeError, match='tool.di_effect.python section is missing or invalid'):
        load_python_config(tmp_path)


def test_get_python_default_requires_non_empty_default(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'di_effect': {'python': {'default': ''}}}},
    )

    with pytest.raises(ValueError, match='Python policy values must be non-empty strings'):
        get_python_default(tmp_path)


def test_require_python_config_value_supports_fallback_key() -> None:
    assert (
        require_python_config_value(
            {'default': '3.12'},
            key='mypy',
            alternate_key='default',
        )
        == '3.12'
    )


def test_require_python_config_value_requires_key_when_missing() -> None:
    with pytest.raises(ValueError, match='tool.di_effect.python.ty is required'):
        require_python_config_value({}, key='ty')


def test_parse_python_major_minor_parses_version_text() -> None:
    assert parse_python_major_minor('python3.12', label='tool.di_effect.python.ty') == (3, 12)


def test_require_python_config_version_rejects_invalid_value() -> None:
    with pytest.raises(ValueError, match='Invalid python version in tool.di_effect.python.ty'):
        require_python_config_version({'ty': 'stable'}, key='ty')
