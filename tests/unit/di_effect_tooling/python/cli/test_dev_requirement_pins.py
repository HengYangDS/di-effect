"""Tests for Python CLI dev-requirement pin helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.python.cli._dev_requirement_pins import DevRequirementPinError
from di_effect_tooling.python.cli._dev_requirement_pins import load_exact_dev_requirement_version

# ============================================================================
# Tests
# ============================================================================


def test_load_exact_dev_requirement_version_reads_marker_pin(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'dev_requirements': {
                        'markers': {
                            "python_version >= '3.12'": [
                                'ruff==0.15.16',
                                'ty==0.0.43',
                            ],
                        },
                    },
                },
            },
        },
    )

    version = load_exact_dev_requirement_version(tmp_path, 'ty')

    assert version == '0.0.43'


def test_load_exact_dev_requirement_version_rejects_range_pin(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'dev_requirements': {
                        'base': [
                            'ty>=0.0.43',
                        ],
                    },
                },
            },
        },
    )

    with pytest.raises(DevRequirementPinError):
        load_exact_dev_requirement_version(tmp_path, 'ty')
