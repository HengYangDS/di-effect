"""Tests for CDC event normalization."""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Dict

import pytest

from di_effect_data.cdc.events.normalize import normalize_cdc_event
from di_effect_data.cdc.events.normalize import payload_hash
from di_effect_data.cdc.events.normalize import payload_text

# ============================================================================
# Private Helpers
# ============================================================================


def _sample_event() -> Dict[str, object]:
    return {
        'pk': '1',
        'op': 'c',
        'source_ts': '2026-01-01T00:00:00',
        'source_seq': 1,
        'ingest_ts': '2026-01-01T00:00:01',
        'payload': {'order_id': 1, 'amount': 10.0},
        'binlog_file': 'mysql-bin.000001',
        'log_pos': 10,
    }


# ============================================================================
# Tests
# ============================================================================


def test_normalize_cdc_event_populates_fields() -> None:
    event = _sample_event()
    normalized = normalize_cdc_event(event)
    assert normalized['op'] == 'c'
    assert normalized['source_ts'] == event['source_ts']
    assert normalized['source_seq'] == 1
    assert normalized['payload'] == event['payload']
    assert normalized['hash'].startswith('sha256:')
    assert 'op_type' not in normalized
    assert 'op_ts' not in normalized


def test_normalize_cdc_event_errors() -> None:
    with pytest.raises(ValueError):
        normalize_cdc_event({'op': 'c', 'source_ts': '2026-01-01T00:00:00', 'payload': {}})
    with pytest.raises(ValueError):
        normalize_cdc_event(
            {'pk': '1', 'op': 'x', 'source_ts': '2026-01-01T00:00:00', 'payload': {}}
        )
    with pytest.raises(ValueError):
        normalize_cdc_event({'pk': '1', 'op': 'c', 'payload': {}})
    with pytest.raises(ValueError):
        normalize_cdc_event({'pk': '1', 'source_ts': '2026-01-01T00:00:00', 'payload': {}})
    with pytest.raises(ValueError):
        normalize_cdc_event({'pk': '1', 'op': 'c', 'source_ts': '2026-01-01T00:00:00'})
    base = {'pk': '1', 'op': 'c', 'source_ts': '2026-01-01T00:00:00', 'payload': {}}
    deprecated_cases = [
        ('op_type', 'c'),
        ('op_ts', '2026-01-01T00:00:00'),
        ('payload_hash', 'sha256:deadbeef'),
        ('after', {'order_id': 1}),
        ('before', {'order_id': 1}),
        ('data', {'order_id': 1}),
        ('ts', '2026-01-01T00:00:00'),
    ]
    for key, value in deprecated_cases:
        with pytest.raises(ValueError, match='deprecated'):
            normalize_cdc_event(dict(base, **{key: value}))


def test_payload_text_and_hash() -> None:
    payload = {'b': 1, 'a': 2}
    assert payload_text(payload) == json.dumps(payload, sort_keys=True)
    assert payload_text('payload') == 'payload'
    digest = payload_hash(payload)
    assert digest.startswith('sha256:')
