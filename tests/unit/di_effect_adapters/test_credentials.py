"""Tests for di_effect_adapters.storage.credentials."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.storage.credentials import AwsCredentials
from di_effect_adapters.storage.credentials import aws_credentials_from_mapping
from di_effect_adapters.storage.credentials import create_boto3_client
from di_effect_adapters.storage.credentials import create_boto3_resource
from di_effect_adapters.storage.credentials import create_boto3_session
from di_effect_adapters.storage.credentials import load_aws_credentials
from di_effect_adapters.storage.credentials import resolve_aws_region

# ============================================================================
# Tests
# ============================================================================


def test_resolve_aws_region_primary_and_fallback() -> None:
    assert resolve_aws_region({"AWS_REGION": " us-east-1 "}) == "us-east-1"
    assert resolve_aws_region({"AWS_DEFAULT_REGION": " eu-west-1 "}) == "eu-west-1"
    assert resolve_aws_region({}) is None


def test_load_aws_credentials_missing_values() -> None:
    assert load_aws_credentials({}) is None
    assert load_aws_credentials({"AWS_ACCESS_KEY_ID": "value"}) is None


def test_load_aws_credentials_complete() -> None:
    creds = load_aws_credentials(
        {
            "AWS_ACCESS_KEY_ID": " AKIA ",
            "AWS_SECRET_ACCESS_KEY": " secret ",
            "AWS_SESSION_TOKEN": " token ",
            "AWS_DEFAULT_REGION": " us-east-2 ",
        }
    )

    assert isinstance(creds, AwsCredentials)
    assert creds.access_key_id == "AKIA"
    assert creds.secret_access_key == "secret"
    assert creds.session_token == "token"
    assert creds.region == "us-east-2"


def test_aws_credentials_from_mapping_missing_values() -> None:
    assert aws_credentials_from_mapping(None) is None
    assert aws_credentials_from_mapping({"aws_access_key_id": "value"}) is None


def test_aws_credentials_from_mapping_complete() -> None:
    creds = aws_credentials_from_mapping(
        {
            "aws_access_key_id": " access ",
            "aws_secret_access_key": " secret ",
            "aws_session_token": " token ",
            "aws_region": " us-east-1 ",
        }
    )

    assert isinstance(creds, AwsCredentials)
    assert creds.access_key_id == "access"
    assert creds.secret_access_key == "secret"
    assert creds.session_token == "token"
    assert creds.region == "us-east-1"


def test_aws_credentials_optional_fields_absent() -> None:
    creds = AwsCredentials("access", "secret")
    assert creds.session_token is None
    assert creds.region is None


def test_aws_credentials_validate_inputs() -> None:
    with pytest.raises(ValueError):
        AwsCredentials(" ", "secret")
    with pytest.raises(ValueError):
        AwsCredentials("access", " ")


def test_create_boto3_session_with_fake_module() -> None:
    created = {}

    class FakeSession:
        def __init__(self, **kwargs: object) -> None:
            created.update(kwargs)

    class FakeBoto3:
        Session = FakeSession

    creds = AwsCredentials("access", "secret", session_token="token", region="us-east-2")
    session = create_boto3_session(
        credentials=creds,
        region="us-east-1",
        boto3_module=FakeBoto3,
    )

    assert isinstance(session, FakeSession)
    assert created["aws_access_key_id"] == "access"
    assert created["aws_secret_access_key"] == "secret"
    assert created["aws_session_token"] == "token"
    assert created["region_name"] == "us-east-1"


def test_create_boto3_session_session_module_fallback() -> None:
    created = {}

    class FakeSession:
        def __init__(self, **kwargs: object) -> None:
            created.update(kwargs)

    class FakeSessionModule:
        Session = FakeSession

    class FakeBoto3:
        session = FakeSessionModule

    session = create_boto3_session(
        profile="default",
        boto3_module=FakeBoto3,
    )

    assert isinstance(session, FakeSession)
    assert created["profile_name"] == "default"


def test_create_boto3_session_uses_environ_defaults() -> None:
    created = {}

    class FakeSession:
        def __init__(self, **kwargs: object) -> None:
            created.update(kwargs)

    class FakeBoto3:
        Session = FakeSession

    session = create_boto3_session(
        environ={
            "AWS_ACCESS_KEY_ID": "access",
            "AWS_SECRET_ACCESS_KEY": "secret",
            "AWS_DEFAULT_REGION": "us-west-2",
        },
        boto3_module=FakeBoto3,
    )

    assert isinstance(session, FakeSession)
    assert created["aws_access_key_id"] == "access"
    assert created["aws_secret_access_key"] == "secret"
    assert created["region_name"] == "us-west-2"


def test_create_boto3_session_missing_factory() -> None:
    class FakeBoto3:
        pass

    with pytest.raises(AttributeError):
        create_boto3_session(boto3_module=FakeBoto3)


def test_create_boto3_session_missing_callable_in_session_module() -> None:
    class FakeSessionModule:
        Session = object()

    class FakeBoto3:
        session = FakeSessionModule

    with pytest.raises(AttributeError):
        create_boto3_session(boto3_module=FakeBoto3)


def test_create_boto3_client_uses_session() -> None:
    class FakeSession:
        def __init__(self) -> None:
            self.calls = []

        def client(self, service_name: object, **kwargs: object) -> object:
            self.calls.append((service_name, kwargs))
            return "client:" + service_name

    session = FakeSession()
    client = create_boto3_client("s3", session=session, endpoint_url="http://localhost")
    assert client == "client:s3"
    assert session.calls == [("s3", {"endpoint_url": "http://localhost"})]


def test_create_boto3_client_uses_boto3_module() -> None:
    class FakeSession:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

        def client(self, service_name: object, **kwargs: object) -> object:
            return (service_name, kwargs, self.kwargs)

    class FakeBoto3:
        Session = FakeSession

    result = create_boto3_client("sqs", region="us-east-1", boto3_module=FakeBoto3)
    assert result[0] == "sqs"
    assert result[2]["region_name"] == "us-east-1"


def test_create_boto3_client_missing_factory() -> None:
    class FakeSession:
        pass

    with pytest.raises(AttributeError):
        create_boto3_client("s3", session=FakeSession())


def test_create_boto3_resource_uses_session() -> None:
    class FakeSession:
        def __init__(self) -> None:
            self.calls = []

        def resource(self, service_name: object, **kwargs: object) -> object:
            self.calls.append((service_name, kwargs))
            return "resource:" + service_name

    session = FakeSession()
    resource = create_boto3_resource("dynamodb", session=session, config="x")
    assert resource == "resource:dynamodb"
    assert session.calls == [("dynamodb", {"config": "x"})]


def test_create_boto3_resource_uses_boto3_module() -> None:
    class FakeSession:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

        def resource(self, service_name: object, **kwargs: object) -> object:
            return (service_name, kwargs, self.kwargs)

    class FakeBoto3:
        Session = FakeSession

    result = create_boto3_resource("s3", profile="default", boto3_module=FakeBoto3)
    assert result[0] == "s3"
    assert result[2]["profile_name"] == "default"


def test_create_boto3_resource_missing_factory() -> None:
    class FakeSession:
        pass

    with pytest.raises(AttributeError):
        create_boto3_resource("s3", session=FakeSession())
