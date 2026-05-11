"""Tests for di-effect-security helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_security.security as sec_module
from di_effect_core.exceptions.resolution.optional import DependencyError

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


def test_bcrypt_helpers(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyBcrypt:
        def gensalt(self, rounds: object) -> bytes:
            return b'salt-%d' % rounds

        def hashpw(self, password: object, salt: object) -> object:
            return b'hash-' + password + b'-' + salt

        def checkpw(self, password: object, hashed: object) -> object:
            return hashed == b'hash-' + password + b'-salt-12'

    monkeypatch.setattr(sec_module, '_BCRYPT', FakeOptional(True, DummyBcrypt()))
    hashed = sec_module.hash_password(b'pw')
    assert hashed == b'hash-pw-salt-12'
    assert sec_module.verify_password(b'pw', hashed) is True


def test_jwt_helpers(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyJwt:
        def encode(self, payload: object, secret: object, algorithm: object = 'HS256') -> object:
            return 'token:' + payload['sub'] + ':' + secret + ':' + algorithm

        def decode(self, token: object, secret: object, algorithms: object = None) -> object:
            return {'token': token, 'secret': secret, 'algorithms': algorithms}

    monkeypatch.setattr(sec_module, '_JWT', FakeOptional(True, DummyJwt()))
    token = sec_module.encode_jwt({'sub': 'user'}, 'secret')
    assert token == 'token:user:secret:HS256'
    decoded = sec_module.decode_jwt(token, 'secret')
    assert decoded['secret'] == 'secret'


def test_jwt_bytes_token(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyJwt:
        def encode(self, payload: object, secret: object, algorithm: object = 'HS256') -> bytes:
            return b'bytes-token'

        def decode(self, token: object, secret: object, algorithms: object = None) -> object:
            return {'token': token}

    monkeypatch.setattr(sec_module, '_JWT', FakeOptional(True, DummyJwt()))
    token = sec_module.encode_jwt({'sub': 'x'}, 'secret')
    assert token == 'bytes-token'


def test_require_cryptography(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()
    monkeypatch.setattr(sec_module, '_CRYPTOGRAPHY', FakeOptional(True, sentinel))
    assert sec_module.require_cryptography('crypto') is sentinel


def test_security_dependency_errors_are_normalized(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sec_module, '_BCRYPT', FakeOptional(False))

    try:
        sec_module.hash_password(b'pw')
    except DependencyError as exc:
        assert 'Failed to import bcrypt' in exc.message
    else:
        raise AssertionError('expected DependencyError')
