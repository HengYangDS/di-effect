"""Tests for di_effect_adapters.cloud.oss."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.object_store import parse_object_store_uri
from di_effect_adapters.cloud.oss import OssCredentials
from di_effect_adapters.cloud.oss import create_oss_auth
from di_effect_adapters.cloud.oss import create_oss_bucket
from di_effect_adapters.cloud.oss import load_oss_credentials
from di_effect_adapters.cloud.oss import read_oss_object
from di_effect_adapters.cloud.oss import write_oss_object

# ============================================================================
# Tests
# ============================================================================


def test_load_oss_credentials_missing_values():
    assert load_oss_credentials({}) is None
    assert load_oss_credentials({'OSS_ACCESS_KEY_ID': 'value'}) is None
    assert (
        load_oss_credentials({'OSS_ACCESS_KEY_ID': 'value', 'OSS_ACCESS_KEY_SECRET': 'secret'})
        is None
    )


def test_load_oss_credentials_complete():
    creds = load_oss_credentials(
        {
            'OSS_ACCESS_KEY_ID': ' id ',
            'OSS_ACCESS_KEY_SECRET': ' secret ',
            'OSS_ENDPOINT': ' https://oss.example.com ',
            'OSS_SECURITY_TOKEN': ' token ',
        }
    )

    assert isinstance(creds, OssCredentials)
    assert creds.access_key_id == 'id'
    assert creds.access_key_secret == 'secret'
    assert creds.endpoint == 'https://oss.example.com'
    assert creds.security_token == 'token'


def test_oss_credentials_validate_inputs():
    with pytest.raises(ValueError):
        OssCredentials(' ', 'secret', 'endpoint')
    with pytest.raises(ValueError):
        OssCredentials('access', ' ', 'endpoint')
    with pytest.raises(ValueError):
        OssCredentials('access', 'secret', ' ')


def test_create_oss_auth_missing_credentials():
    with pytest.raises(ValueError):
        create_oss_auth(environ={})


def test_create_oss_auth_missing_factory():
    class FakeOss2:
        pass

    creds = OssCredentials('access', 'secret', 'endpoint')
    with pytest.raises(AttributeError):
        create_oss_auth(credentials=creds, oss2_module=FakeOss2)


def test_create_oss_auth_missing_sts_factory():
    class FakeOss2:
        Auth = object()

    creds = OssCredentials('access', 'secret', 'endpoint', security_token='token')
    with pytest.raises(AttributeError):
        create_oss_auth(credentials=creds, oss2_module=FakeOss2)


def test_create_oss_auth_uses_auth():
    created = {}

    class FakeAuth:
        def __init__(self, access_key_id, access_key_secret):
            created['args'] = (access_key_id, access_key_secret)

    class FakeOss2:
        Auth = FakeAuth

    creds = OssCredentials('access', 'secret', 'endpoint')
    auth = create_oss_auth(credentials=creds, oss2_module=FakeOss2)

    assert isinstance(auth, FakeAuth)
    assert created['args'] == ('access', 'secret')


def test_create_oss_auth_uses_sts_auth():
    created = {}

    class FakeStsAuth:
        def __init__(self, access_key_id, access_key_secret, security_token):
            created['args'] = (access_key_id, access_key_secret, security_token)

    class FakeOss2:
        StsAuth = FakeStsAuth

    creds = OssCredentials('access', 'secret', 'endpoint', security_token='token')
    auth = create_oss_auth(credentials=creds, oss2_module=FakeOss2)

    assert isinstance(auth, FakeStsAuth)
    assert created['args'] == ('access', 'secret', 'token')


def test_create_oss_bucket_missing_credentials():
    with pytest.raises(ValueError):
        create_oss_bucket('bucket', environ={})


def test_create_oss_bucket_missing_factory():
    class FakeAuth:
        def __init__(self, access_key_id, access_key_secret):
            pass

    class FakeOss2:
        Auth = FakeAuth

    creds = OssCredentials('access', 'secret', 'endpoint')
    with pytest.raises(AttributeError):
        create_oss_bucket('bucket', credentials=creds, oss2_module=FakeOss2)


def test_create_oss_bucket_uses_auth_and_endpoint():
    created = {}

    class FakeAuth:
        def __init__(self, access_key_id, access_key_secret):
            created['auth'] = (access_key_id, access_key_secret)

    class FakeBucket:
        def __init__(self, auth, endpoint, bucket_name):
            created['bucket'] = (auth, endpoint, bucket_name)

    class FakeOss2:
        Auth = FakeAuth
        Bucket = FakeBucket

    creds = OssCredentials('access', 'secret', 'https://oss.example.com')
    bucket = create_oss_bucket(
        ' demo-bucket ',
        endpoint=' https://override.example.com ',
        credentials=creds,
        oss2_module=FakeOss2,
    )

    assert isinstance(bucket, FakeBucket)
    assert created['auth'] == ('access', 'secret')
    assert created['bucket'][1] == 'https://override.example.com'
    assert created['bucket'][2] == 'demo-bucket'


def test_parse_oss_uri():
    assert parse_object_store_uri('oss://bucket/key', scheme='oss') == ('bucket', 'key')
    with pytest.raises(ValueError):
        parse_object_store_uri('http://bucket/key', scheme='oss')
    with pytest.raises(ValueError):
        parse_object_store_uri('oss://bucket/', scheme='oss')


def test_read_write_oss_object_with_bucket():
    class FakeObject:
        def __init__(self, payload):
            self._payload = payload

        def read(self):
            return self._payload

    class FakeBucket:
        def __init__(self):
            self.put_calls = []

        def get_object(self, key):
            return FakeObject(b'data')

        def put_object(self, key, payload):
            self.put_calls.append((key, payload))

    bucket = FakeBucket()
    payload = read_oss_object('oss://bucket/key', bucket=bucket)
    assert payload == b'data'
    size = write_oss_object('oss://bucket/key', 'value', bucket=bucket)
    assert size == 5
    assert bucket.put_calls == [('key', b'value')]


def test_read_oss_object_requires_getter():
    class FakeBucket:
        get_object = None

    with pytest.raises(AttributeError):
        read_oss_object('oss://bucket/key', bucket=FakeBucket())


def test_write_oss_object_requires_putter():
    class FakeBucket:
        put_object = None

    with pytest.raises(AttributeError):
        write_oss_object('oss://bucket/key', b'data', bucket=FakeBucket())


def test_write_oss_object_coerces_bytearray():
    class FakeBucket:
        def __init__(self):
            self.payloads = []

        def put_object(self, _key, payload):
            self.payloads.append(payload)

    bucket = FakeBucket()
    size = write_oss_object('oss://bucket/key', bytearray(b'data'), bucket=bucket)
    assert size == 4
    assert bucket.payloads == [b'data']


def test_write_oss_object_rejects_invalid_payload():
    class FakeBucket:
        def put_object(self, _key, _payload):
            raise AssertionError('should not be called')

    with pytest.raises(TypeError):
        write_oss_object('oss://bucket/key', 123, bucket=FakeBucket())
