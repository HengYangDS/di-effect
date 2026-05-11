"""Tests for connector metadata access helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_data.io.connectors.access as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_params_returns_copy_of_mapping() -> None:
    metadata = {'source.params': {'encoding': 'utf-8'}}

    params = module.resolve_params(metadata, 'source.params')

    assert params == {'encoding': 'utf-8'}
    assert params is not metadata['source.params']


def test_resolve_params_returns_empty_mapping_when_missing() -> None:
    assert module.resolve_params({}, 'source.params') == {}


def test_resolve_params_rejects_non_mapping_values() -> None:
    with pytest.raises(TypeError, match='source.params must be a mapping'):
        module.resolve_params({'source.params': ['utf-8']}, 'source.params')


def test_require_path_returns_normalized_non_empty_string() -> None:
    assert module.require_path({'source.path': '  var/data/file.csv  '}, 'source.path') == (
        'var/data/file.csv'
    )


def test_require_path_rejects_missing_or_empty_values() -> None:
    with pytest.raises(ValueError, match='source.path must be a non-empty string'):
        module.require_path({}, 'source.path')

    with pytest.raises(ValueError, match='source.path must be a non-empty string'):
        module.require_path({'source.path': '   '}, 'source.path')
