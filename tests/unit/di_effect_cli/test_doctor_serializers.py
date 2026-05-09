"""Tests for doctor serializers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_cli.doctor.output.serializers as serializers
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


def test_safe_json_handles_collections() -> None:
    value = {'a': {1, 2}, 'b': ['x', {'y': 3}]}
    payload = serializers.safe_json(value)
    assert set(payload['a']) == {1, 2}
    assert payload['b'][1]['y'] == 3


def test_safe_json_falls_back_to_str() -> None:
    class Dummy:
        def __str__(self) -> str:
            return 'dummy'

    assert serializers.safe_json(Dummy()) == 'dummy'


def test_format_value_falls_back_to_repr() -> None:
    class Unserializable:
        def __repr__(self) -> str:
            return '<Unserializable>'

    assert serializers.format_value(Unserializable()) == '<Unserializable>'


def test_emit_json_writes_to_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    serializers.emit_json({'alpha': 1})
    captured = capsys.readouterr()
    assert parse_json_mapping_text(captured.out) == {'alpha': 1}


def test_dump_json_helpers(tmp_path: Path) -> None:
    payload = {'b': 2, 'a': 1}
    dumped = serializers.dump_json(payload)
    assert parse_json_mapping_text(dumped) == payload

    line = serializers.json_line(payload)
    assert line.endswith('\n')
    assert parse_json_mapping_text(line) == payload

    target = tmp_path / 'payload.json'
    serializers.write_json(target, payload)
    assert load_json_mapping_file(target) == payload
