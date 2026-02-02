"""Tests for schema checkpoint helpers."""

import pytest

from di_effect_dataeng.schema_checkpoint import build_schema_checkpoint
from di_effect_dataeng.schema_checkpoint import validate_schema_checkpoint


def test_build_schema_checkpoint_from_mapping():
    checkpoint = build_schema_checkpoint({'order_id': 1, 'amount': 10.0}, name='orders', version='1')
    assert checkpoint['name'] == 'orders'
    assert checkpoint['version'] == '1'
    assert 'order_id' in checkpoint['columns']


def test_validate_schema_checkpoint():
    data = {'order_id': 1, 'amount': 10.0}
    checkpoint = build_schema_checkpoint(data, name='orders', version='1')
    assert validate_schema_checkpoint(data, checkpoint) is True
    with pytest.raises(ValueError):
        validate_schema_checkpoint({'order_id': 1}, checkpoint)
