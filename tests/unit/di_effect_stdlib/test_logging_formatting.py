"""Tests for logging formatting helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from collections import OrderedDict
from datetime import datetime
from datetime import timedelta
from datetime import timezone

import pytest

import di_effect_stdlib.logging.formatting as log_format
import di_effect_stdlib.runtime.time as runtime_time
from di_effect_core.serde.core import safe_encode
from tests._json import parse_json_mapping_text

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _reload_formatting() -> None:
    importlib.reload(log_format)
    importlib.reload(runtime_time)


# ============================================================================
# Tests
# ============================================================================


def test_utc_now_format() -> None:
    value = runtime_time.utc_now()
    parsed = datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    assert parsed.tzinfo is timezone.utc


def test_format_utc_timestamp_normalizes_offset_value() -> None:
    value = runtime_time.format_utc_timestamp(
        datetime(2025, 1, 1, 8, 0, tzinfo=timezone(timedelta(hours=8)))
    )
    assert value == '2025-01-01T00:00:00Z'


def test_format_utc_timestamp_assumes_naive_utc() -> None:
    value = runtime_time.format_utc_timestamp(datetime(2025, 1, 1, 8, 0))
    assert value == '2025-01-01T08:00:00Z'


def test_utc_now_token_format() -> None:
    value = runtime_time.utc_now_token()
    parsed = datetime.strptime(value, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
    assert parsed.tzinfo is timezone.utc


def test_format_utc_token_normalizes_offset_value() -> None:
    value = runtime_time.format_utc_token(
        datetime(2025, 1, 1, 8, 0, tzinfo=timezone(timedelta(hours=8))),
        separator='_',
        suffix='',
    )
    assert value == '20250101_000000'


def test_format_fields_preserves_order() -> None:
    fields = OrderedDict([('alpha', 1), ('beta', 'x')])
    assert log_format.format_fields(fields) == 'alpha=1 beta=x'


def test_format_message_with_template() -> None:
    message = log_format.format_message('hello {user}', {'user': 'bob'})
    assert message == 'hello bob'


def test_format_message_fallback_on_format_error() -> None:
    message = log_format.format_message('hello {user}', {'name': 'bob'})
    assert message == 'hello {user} name=bob'


def test_format_fields_quotes_ambiguous_values() -> None:
    fields = OrderedDict([('user', 'Ada Lovelace'), ('items', ['alpha', 'beta'])])
    assert log_format.format_fields(fields) == 'user="Ada Lovelace" items=["alpha", "beta"]'


def test_format_json_message_encodes_fields() -> None:
    when = datetime(2025, 1, 1, tzinfo=timezone.utc)
    payload = parse_json_mapping_text(log_format.format_json_message('hi', 'info', {'when': when}))
    assert payload['message'] == 'hi'
    assert payload['level'] == 'info'
    assert payload['when'] == safe_encode(when)
    assert 'ts' in payload
