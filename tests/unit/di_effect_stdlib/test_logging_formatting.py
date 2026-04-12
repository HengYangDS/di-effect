"""Tests for logging formatting helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from collections import OrderedDict
from datetime import datetime
from datetime import timezone

import pytest

import di_effect_stdlib.logging.formatting as log_format
from di_effect_core.serde.core import safe_encode
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


@pytest.fixture(autouse=True)
def _reload_formatting():
    importlib.reload(log_format)


def test_utc_now_format():
    value = log_format.utc_now()
    parsed = datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    assert parsed.tzinfo is timezone.utc


def test_format_fields_preserves_order():
    fields = OrderedDict([('alpha', 1), ('beta', 'x')])
    assert log_format.format_fields(fields) == 'alpha=1 beta=x'


def test_format_message_with_template():
    message = log_format.format_message('hello {user}', {'user': 'bob'})
    assert message == 'hello bob'


def test_format_message_fallback_on_format_error():
    message = log_format.format_message('hello {user}', {'name': 'bob'})
    assert message == 'hello {user} name=bob'


def test_format_fields_quotes_ambiguous_values():
    fields = OrderedDict([('user', 'Ada Lovelace'), ('items', ['alpha', 'beta'])])
    assert log_format.format_fields(fields) == 'user="Ada Lovelace" items=["alpha", "beta"]'


def test_format_json_message_encodes_fields():
    when = datetime(2025, 1, 1, tzinfo=timezone.utc)
    payload = parse_json_mapping_text(log_format.format_json_message('hi', 'info', {'when': when}))
    assert payload['message'] == 'hi'
    assert payload['level'] == 'info'
    assert payload['when'] == safe_encode(when)
    assert 'ts' in payload
