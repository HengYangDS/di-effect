"""Tests for stdlib serialization helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_stdlib.interop.serialization as ser_module

# ============================================================================
# Fakes
# ============================================================================


class FakeOptional:
    def __init__(self, available: object, module: object = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: object = '') -> object:
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_json_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ser_module, '_ORJSON', FakeOptional(False))
    payload = ser_module.json_dumps({'a': 1})
    assert isinstance(payload, (bytes, bytearray))
    assert ser_module.json_loads(payload) == {'a': 1}


def test_json_loads_string(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ser_module, '_ORJSON', FakeOptional(False))
    assert ser_module.json_loads('{"b": 2}') == {'b': 2}


def test_msgpack_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyMsgpack:
        def packb(self, value: object, use_bin_type: object = True) -> bytes:
            return b'packed'

        def unpackb(self, payload: object, raw: object = False) -> object:
            return {'ok': payload == b'packed'}

    monkeypatch.setattr(ser_module, '_MSGPACK', FakeOptional(True, DummyMsgpack()))
    assert ser_module.msgpack_dumps({'a': 1}) == b'packed'
    assert ser_module.msgpack_loads(b'packed') == {'ok': True}


def test_orjson_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyOrjson:
        def dumps(self, value: object) -> object:
            return b'json:' + str(value).encode('utf-8')

        def loads(self, payload: object) -> object:
            if isinstance(payload, (bytes, bytearray)):
                payload = payload.decode('utf-8')
            return {'raw': payload}

    monkeypatch.setattr(ser_module, '_ORJSON', FakeOptional(True, DummyOrjson()))
    assert ser_module.json_dumps({'x': 2}) == b"json:{'x': 2}"
    assert ser_module.json_loads(b'json:demo') == {'raw': 'json:demo'}


def test_msgspec_json_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyJson:
        @staticmethod
        def encode(value: object) -> object:
            return b'json:' + str(value).encode('utf-8')

        @staticmethod
        def decode(payload: object) -> object:
            if isinstance(payload, (bytes, bytearray)):
                payload = payload.decode('utf-8')
            return {'raw': payload}

    class DummyMsgspec:
        json = DummyJson

    monkeypatch.setattr(ser_module, '_MSGSPEC', FakeOptional(True, DummyMsgspec()))
    assert ser_module.msgspec_json_dumps({'x': 2}) == b"json:{'x': 2}"
    assert ser_module.msgspec_json_loads(b'json:demo') == {'raw': 'json:demo'}


def test_msgspec_msgpack_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyMsgpack:
        @staticmethod
        def encode(value: object) -> object:
            return b'packed:' + str(value).encode('utf-8')

        @staticmethod
        def decode(payload: object) -> object:
            if isinstance(payload, (bytes, bytearray)):
                payload = payload.decode('utf-8')
            return {'raw': payload}

    class DummyMsgspec:
        msgpack = DummyMsgpack

    monkeypatch.setattr(ser_module, '_MSGSPEC', FakeOptional(True, DummyMsgspec()))
    assert ser_module.msgspec_msgpack_dumps({'y': 3}) == b"packed:{'y': 3}"
    assert ser_module.msgspec_msgpack_loads(b"packed:{'y': 3}") == {'raw': "packed:{'y': 3}"}
