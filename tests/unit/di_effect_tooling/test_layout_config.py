"""Tests for di_effect_tooling.repo.layout_config."""

import pytest

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.repo import layout_config as module


def test_coerce_layout_mapping_ignores_meta_table() -> None:
    result = module._coerce_layout_mapping(  # noqa: SLF001
        {
            'var_dirname': 'var',
            'meta': {
                'version': 1,
                'owner': 'architecture-committee',
            },
        }
    )

    assert result == {'var_dirname': 'var'}


def test_coerce_layout_mapping_rejects_non_string_override() -> None:
    with pytest.raises(ConfigError):
        module._coerce_layout_mapping({'var_dirname': 1})  # noqa: SLF001
