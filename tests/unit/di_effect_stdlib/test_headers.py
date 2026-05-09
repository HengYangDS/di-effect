"""Tests for stdlib header utilities."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_stdlib.interop.headers import coerce_header_value
from di_effect_stdlib.interop.headers import find_header_value
from di_effect_stdlib.interop.headers import header_mapping_from
from di_effect_stdlib.interop.headers import iter_headers
from di_effect_stdlib.interop.headers import normalize_header_name

# ============================================================================
# Tests
# ============================================================================


def test_normalize_header_name_lowercases_and_strips() -> None:
    assert normalize_header_name('  X-Request-Id  ') == 'x-request-id'


def test_normalize_header_name_rejects_empty() -> None:
    with pytest.raises(ValueError):
        normalize_header_name('')


def test_coerce_header_value_handles_none_and_bytes() -> None:
    assert coerce_header_value(None, field='x') is None
    assert coerce_header_value(b'  ok  ', field='x') == 'ok'


def test_coerce_header_value_strips_and_rejects_invalid() -> None:
    assert coerce_header_value('  value  ', field='x') == 'value'
    assert coerce_header_value('   ', field='x') is None
    with pytest.raises(TypeError):
        coerce_header_value(123, field='x')


def test_iter_headers_handles_none_and_mapping() -> None:
    assert iter_headers(None) == []
    headers = {'X': '1'}
    assert iter_headers(headers) == list(headers.items())


def test_find_header_value_matches_case_insensitive_and_bytes() -> None:
    headers = {'X-Trace-Id': 'abc', b'X-Req': 'req'}
    assert find_header_value(headers, 'x-trace-id') == 'abc'
    assert find_header_value(headers, 'x-req') == 'req'
    assert find_header_value(headers, 'missing') is None


def test_header_mapping_from_coerces_iterables() -> None:
    headers = {'X': '1'}
    assert header_mapping_from(headers) is headers
    assert header_mapping_from([('X', '1')]) == {'X': '1'}
    assert header_mapping_from(None) is None
    assert header_mapping_from(object()) is None
