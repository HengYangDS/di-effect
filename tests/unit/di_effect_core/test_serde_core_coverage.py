"""Coverage-focused tests for serde core helpers."""

# ============================================================================
# Imports
# ============================================================================

import decimal
import enum
import pathlib
import uuid
from typing import NoReturn

import pytest

import di_effect_core.serde.core as serde
from di_effect_core.constants import DEFAULT_MAX_RECURSION_DEPTH

# ============================================================================
# Tests
# ============================================================================


def test_safe_encode_depth_guard() -> None:
    result = serde.safe_encode('value', _depth=DEFAULT_MAX_RECURSION_DEPTH + 1)
    assert result == '<MaxDepthExceeded: str>'


def test_safe_json_encoder_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(_obj: object) -> NoReturn:
        raise TypeError('boom')

    monkeypatch.setattr(serde, 'safe_encode', boom)
    encoder = serde.SafeJSONEncoder()
    with pytest.raises(TypeError):
        encoder.default(object())


def test_safe_encode_custom_encoder_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    class Base:
        pass

    class Child(Base):
        pass

    def encoder(_obj: object) -> object:
        return {'encoded': True}

    monkeypatch.setattr(serde, '_CUSTOM_ENCODERS', {Base: encoder})
    monkeypatch.setattr(serde, '_RESOLVED_ENCODERS_CACHE', {})
    assert serde.safe_encode(Child()) == {'encoded': True}
    assert serde.safe_encode(Child()) == {'encoded': True}


def test_safe_encode_collection_truncation() -> None:
    payload = serde.safe_encode([1, 2, 3], _max_collection_size=1)
    assert payload == [1, '... (truncated, 3 items total)']


def test_safe_encode_collection_cycle_detection() -> None:
    values = []
    payload = serde.safe_encode(values, _seen={id(values)})
    assert payload.startswith('<CycleDetected: list at 0x')


def test_safe_encode_bytes_enum_and_str_convertible() -> None:
    class Color(enum.Enum):
        RED = 'red'

    assert serde.safe_encode(Color.RED) == 'red'
    assert serde.safe_encode(b'hi') == 'hi'
    assert serde.safe_encode(b'\xff') == 'ff'
    assert serde.safe_encode(decimal.Decimal('1.25')) == '1.25'
    assert serde.safe_encode(pathlib.Path('path')) == 'path'
    assert serde.safe_encode(uuid.UUID(int=0)) == '00000000-0000-0000-0000-000000000000'
