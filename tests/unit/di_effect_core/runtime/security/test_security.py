"""Tests for di-effect-security helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_core.runtime.security as sec_module

# ============================================================================
# Helpers
# ============================================================================


class FakeOptional:
    def __init__(self, available, module=None):
        self.available = available
        self._module = module

    def require(self, _feature=''):
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_bcrypt_helpers(monkeypatch):
    class DummyBcrypt:
        def gensalt(self, rounds):
            return b'salt-%d' % rounds

        def hashpw(self, password, salt):
            return b'hash-' + password + b'-' + salt

        def checkpw(self, password, hashed):
            return hashed == b'hash-' + password + b'-salt-12'

    monkeypatch.setattr(sec_module, '_BCRYPT', FakeOptional(True, DummyBcrypt()))
    hashed = sec_module.hash_password(b'pw')
    assert hashed == b'hash-pw-salt-12'
    assert sec_module.verify_password(b'pw', hashed) is True


def test_jwt_helpers(monkeypatch):
    class DummyJwt:
        def encode(self, payload, secret, algorithm='HS256'):
            return 'token:' + payload['sub'] + ':' + secret + ':' + algorithm

        def decode(self, token, secret, algorithms=None):
            return {'token': token, 'secret': secret, 'algorithms': algorithms}

    monkeypatch.setattr(sec_module, '_JWT', FakeOptional(True, DummyJwt()))
    token = sec_module.encode_jwt({'sub': 'user'}, 'secret')
    assert token == 'token:user:secret:HS256'
    decoded = sec_module.decode_jwt(token, 'secret')
    assert decoded['secret'] == 'secret'


def test_jwt_bytes_token(monkeypatch):
    class DummyJwt:
        def encode(self, payload, secret, algorithm='HS256'):
            return b'bytes-token'

        def decode(self, token, secret, algorithms=None):
            return {'token': token}

    monkeypatch.setattr(sec_module, '_JWT', FakeOptional(True, DummyJwt()))
    token = sec_module.encode_jwt({'sub': 'x'}, 'secret')
    assert token == 'bytes-token'


def test_require_cryptography(monkeypatch):
    sentinel = object()
    monkeypatch.setattr(sec_module, '_CRYPTOGRAPHY', FakeOptional(True, sentinel))
    assert sec_module.require_cryptography('crypto') is sentinel
