"""Tests for CSV option normalization."""

# ============================================================================
# Imports
# ============================================================================

import csv

import pytest

import di_effect_data.io.tabular.formats.csv.options as csv_options

# ============================================================================
# Tests
# ============================================================================


def test_csv_option_resolution_defaults_escape() -> None:
    options, fieldnames = csv_options.resolve_csv_writer_options()
    assert fieldnames is None
    assert options['quoting'] == csv.QUOTE_NONE
    assert options['escapechar'] == '\\'
    assert options['extrasaction'] == 'raise'
    assert options['restval'] == ''
    assert options['lineterminator'] == '\n'


def test_csv_option_resolution_invalid_values() -> None:
    with pytest.raises(ValueError):
        csv_options.resolve_csv_options({'csv.quoting': 'invalid'})
    with pytest.raises(TypeError):
        csv_options.resolve_csv_options({'csv.strict': 'maybe'})
    with pytest.raises(TypeError):
        csv_options.resolve_csv_reader_options({'csv.fieldnames': 'bad'})
    with pytest.raises(ValueError):
        csv_options.resolve_csv_writer_options({'csv.extrasaction': 'bad'})


def test_csv_option_resolution_engine_mapping() -> None:
    params = {
        'csv.delimiter': ';',
        'csv.quotechar': "'",
        'csv.quoting': 'minimal',
        'csv.escapechar': '\\',
        'csv.doublequote': False,
        'csv.skipinitialspace': True,
        'csv.lineterminator': '\n',
    }
    pandas = csv_options.resolve_csv_pandas_options(params)
    polars = csv_options.resolve_csv_polars_options(params)
    assert pandas['sep'] == ';'
    assert polars['separator'] == ';'
    assert pandas['quotechar'] == "'"
    assert polars['quote_char'] == "'"
