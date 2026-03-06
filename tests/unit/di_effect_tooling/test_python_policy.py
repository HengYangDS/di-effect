"""Tests for di_effect_tooling.python.policy helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.python.policy import get_python_default
from di_effect_tooling.python.policy import load_python_config

# ============================================================================
# Tests
# ============================================================================


def test_load_python_config_returns_stripped_values(tmp_path: Path):
    (tmp_path / 'pyproject.toml').write_text(
        '\n'.join(
            [
                '[tool.di_effect.python]',
                'default = " 3.12 "',
                'ruff = "3.8"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    config = load_python_config(tmp_path)

    assert config == {'default': '3.12', 'ruff': '3.8'}


def test_load_python_config_requires_python_section(tmp_path: Path):
    (tmp_path / 'pyproject.toml').write_text(
        '[tool.di_effect]\nname = "repo"\n',
        encoding='utf-8',
    )

    with pytest.raises(TypeError, match='tool.di_effect.python section is missing or invalid'):
        load_python_config(tmp_path)


def test_get_python_default_requires_non_empty_default(tmp_path: Path):
    (tmp_path / 'pyproject.toml').write_text(
        '[tool.di_effect.python]\ndefault = ""\n',
        encoding='utf-8',
    )

    with pytest.raises(ValueError, match='Python policy values must be non-empty strings'):
        get_python_default(tmp_path)
