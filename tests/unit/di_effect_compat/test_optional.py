"""Tests for optional compat helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_compat import optional as compat

# ============================================================================
# Tests
# ============================================================================


def test_optional_available_override():
    stub = type('Stub', (), {'available': False})()
    assert compat.optional_available(stub, override=True) is True
    assert compat.optional_available(stub, override=False) is False


def test_optional_available_fallback():
    stub = type('Stub', (), {'available': True})()
    assert compat.optional_available(stub) is True


def test_optional_proxy_available_stdlib():
    option = compat.optional('json')
    assert option.available is True
    module = option.require('json support')
    assert module.__name__ == 'json'


def test_optional_proxy_missing_module():
    option = compat.optional('missing_pkg_compat_12345')
    assert option.available is False
    with pytest.raises(compat.OptionalDependencyError):
        option.require('missing feature')


def test_optional_proxy_spec_mismatch():
    option = compat.optional('json', '>=99', import_path='json')
    assert option.available is False


def test_parse_spec_and_matches_spec():
    assert compat._parse_spec(None) is None
    assert compat._parse_spec('>=2.4') == ('>=', 2)
    assert compat._parse_spec('<3') == ('<', 3)
    assert compat._parse_spec('invalid[') is None
    assert compat._parse_spec('>=bad') is None
    assert compat._matches_spec('2.1.0', '>=2') is True
    assert compat._matches_spec('1.0.0', '>=2') is False
    assert compat._matches_spec('1.0.0', '<2') is True
    assert compat._matches_spec('3.0.0', '<2') is False
    assert compat._matches_spec('bad', '>=2') is False
    assert compat._matches_spec('1.0.0', 'invalid[') is True
