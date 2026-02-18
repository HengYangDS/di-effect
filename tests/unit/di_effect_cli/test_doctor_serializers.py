"""Tests for doctor serializers."""

# ============================================================================
# Imports
# ============================================================================

import json

from di_effect_cli.doctor import serializers

# ============================================================================
# Tests
# ============================================================================


def test_safe_json_handles_collections():
    value = {'a': {1, 2}, 'b': ['x', {'y': 3}]}
    payload = serializers._safe_json(value)
    assert set(payload['a']) == {1, 2}
    assert payload['b'][1]['y'] == 3


def test_safe_json_falls_back_to_str():
    class Dummy:
        def __str__(self) -> str:
            return 'dummy'

    assert serializers._safe_json(Dummy()) == 'dummy'


def test_format_value_falls_back_to_repr():
    class Unserializable:
        def __repr__(self) -> str:
            return '<Unserializable>'

    assert serializers._format_value(Unserializable()) == '<Unserializable>'


def test_emit_json_writes_to_stdout(capsys):
    serializers._emit_json({'alpha': 1})
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {'alpha': 1}
