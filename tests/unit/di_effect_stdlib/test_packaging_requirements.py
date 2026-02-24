"""Tests for requirement parsing helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.packaging import requirements as requirement_utils

# ============================================================================
# Tests
# ============================================================================


def test_parse_requirement_name_basic():
    assert requirement_utils.parse_requirement_name('requests') == 'requests'


def test_parse_requirement_name_versions():
    assert requirement_utils.parse_requirement_name('Pydantic>=1.0') == 'pydantic'
    assert requirement_utils.parse_requirement_name('attrs==23.1.0') == 'attrs'


def test_parse_requirement_name_extras_and_markers():
    requirement = 'requests[security]>=2.0; python_version < "3.12"'
    assert requirement_utils.parse_requirement_name(requirement) == 'requests'


def test_parse_requirement_name_direct_reference():
    requirement = 'mypkg @ https://example.com/mypkg-1.0-py3-none-any.whl'
    assert requirement_utils.parse_requirement_name(requirement) == 'mypkg'


def test_parse_requirement_name_empty():
    assert requirement_utils.parse_requirement_name('') is None
    assert requirement_utils.parse_requirement_name('  ; python_version > "3.8"') is None
