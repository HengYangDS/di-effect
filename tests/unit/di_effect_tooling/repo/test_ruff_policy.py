"""Tests for di_effect_tooling.repo.policy.checks.quality.ruff."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.repo.policy.checks.quality.ruff import DEFAULT_RUFF_LINE_LENGTH
from di_effect_tooling.repo.policy.checks.quality.ruff import get_ruff_line_length

# ============================================================================
# Tests
# ============================================================================


def test_get_ruff_line_length_returns_configured_value(tmp_path: Path) -> None:
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'ruff': {'line-length': 120}}})

    assert get_ruff_line_length(tmp_path) == 120


def test_get_ruff_line_length_returns_default_when_missing(tmp_path: Path) -> None:
    assert get_ruff_line_length(tmp_path) == DEFAULT_RUFF_LINE_LENGTH


def test_get_ruff_line_length_returns_default_for_invalid_shape(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'ruff': {'line-length': 'wide'}}},
    )

    assert get_ruff_line_length(tmp_path) == DEFAULT_RUFF_LINE_LENGTH
