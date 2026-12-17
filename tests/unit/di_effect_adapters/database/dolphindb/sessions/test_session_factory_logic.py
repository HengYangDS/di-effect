"""Tests for DolphinDB session factory behavior."""

# ============================================================================
# Imports
# ============================================================================

import typing

import pytest

import di_effect_adapters.database.dolphindb.sessions.factory as factory_module
from di_effect_adapters.database.dolphindb.config.connection.connect import DdbConnectOptions
from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.config.connection.session import PROTOCOL_DDB
from di_effect_adapters.database.dolphindb.config.connection.session import DdbSessionOptions
from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session
from tests._dolphindb_config_builders import build_ddb_connection_config
from tests._dolphindb_session_doubles import AddressCredentialSession
from tests._dolphindb_session_doubles import AddressSession
from tests._dolphindb_session_doubles import HostPortSession
from tests._dolphindb_session_doubles import KeywordModule
from tests._dolphindb_session_doubles import KeywordSession
from tests._dolphindb_session_doubles import NoConnectSession
from tests._dolphindb_session_doubles import RecordingSession
from tests._dolphindb_session_doubles import StaticSessionModule

# ============================================================================
# Tests
# ============================================================================


def test_create_dolphindb_session_connects_with_credentials() -> None:
    session = RecordingSession()
    module = StaticSessionModule(session)

    result = create_dolphindb_session(
        "ddb://localhost",
        user="user",
        password="pass",
        module=module,
    )

    assert result is session
    assert session.connected == ("ddb://localhost", "user", "pass")


def test_create_dolphindb_session_handles_missing_connect() -> None:
    session = NoConnectSession()
    module = StaticSessionModule(session)

    result = create_dolphindb_session("ddb://localhost", module=module)

    assert result is session


def test_create_dolphindb_session_handles_host_port_without_credentials() -> None:
    session = HostPortSession()
    module = StaticSessionModule(session)

    result = create_dolphindb_session("ddb://localhost:8848", module=module)

    assert result is session
    assert session.connected == ("localhost", 8848)


def test_create_dolphindb_session_handles_address_without_credentials() -> None:
    session = AddressSession()
    module = StaticSessionModule(session)

    result = create_dolphindb_session("ddb://localhost", module=module)

    assert result is session
    assert session.connected == "ddb://localhost"


def test_create_dolphindb_session_rejects_missing_factory() -> None:
    class _MissingFactoryModule:
        session = None

    with pytest.raises(AttributeError):
        create_dolphindb_session("ddb://localhost", module=_MissingFactoryModule())


def test_create_dolphindb_session_keeps_non_numeric_port() -> None:
    session = AddressCredentialSession()
    module = StaticSessionModule(session)

    result = create_dolphindb_session(
        "ddb://localhost:abc",
        user="user",
        password="pass",
        module=module,
    )

    assert result is session
    assert session.connected == ("ddb://localhost:abc", "user", "pass")


def test_create_dolphindb_session_parses_host_and_port() -> None:
    session = RecordingSession()
    module = StaticSessionModule(session)

    result = create_dolphindb_session(
        "ddb://localhost:8848",
        user="user",
        password="pass",
        module=module,
    )

    assert result is session
    assert session.connected == ("localhost", 8848, "user", "pass")


def test_create_dolphindb_session_falls_back_to_address_only() -> None:
    session = AddressSession()
    module = StaticSessionModule(session)

    result = create_dolphindb_session(
        "ddb://localhost",
        user="user",
        password="pass",
        module=module,
    )

    assert result is session
    assert session.connected == "ddb://localhost"


def test_create_dolphindb_session_prefers_session_class_over_retired_alias() -> None:
    class _DualModule:
        Session = KeywordSession

        @staticmethod
        def session() -> AddressSession:
            raise AssertionError("retired session alias should not be selected")

    result = create_dolphindb_session(
        "ddb://localhost:8848",
        module=_DualModule(),
    )

    assert isinstance(result, KeywordSession)
    assert result.connected["host"] == "localhost"
    assert result.connected["port"] == 8848


def test_create_dolphindb_session_passes_constructor_and_connect_options() -> None:
    result = create_dolphindb_session(
        build_ddb_connection_config(
            "ddb://localhost:8848",
            user="user",
            password="pass",
            session=DdbSessionOptions(
                enable_ssl=True,
                enable_async=True,
                enable_chunk_granularity_config=True,
                compress=True,
                protocol=PROTOCOL_DDB,
                python=True,
                show_output=False,
                sql_std="Oracle",
                parser="python",
            ),
            connect=DdbConnectOptions(
                startup="go",
                high_availability_sites=("localhost:8849",),
                try_reconnect_nums=2,
                read_timeout=5,
                write_timeout=7,
            ),
        ),
        module=KeywordModule(),
    )

    assert isinstance(result, KeywordSession)
    assert result.factory_kwargs["enableSSL"] is True
    assert result.factory_kwargs["enableASYNC"] is True
    assert result.factory_kwargs["enableChunkGranularityConfig"] is True
    assert result.factory_kwargs["compress"] is True
    assert result.factory_kwargs["protocol"] == PROTOCOL_DDB
    assert result.factory_kwargs["python"] is True
    assert result.factory_kwargs["show_output"] is False
    assert result.factory_kwargs["sqlStd"] == "Oracle"
    assert result.factory_kwargs["parser"] == "python"
    assert "keepAliveTime" not in result.factory_kwargs
    assert "enablePickle" not in result.factory_kwargs
    assert result.connected["host"] == "localhost"
    assert result.connected["port"] == 8848
    assert result.connected["userid"] == "user"
    assert result.connected["password"] == "pass"
    assert result.connected["startup"] == "go"
    assert result.connected["highAvailability"] is True
    assert result.connected["highAvailabilitySites"] == ["localhost:8849"]
    assert "reconnect" not in result.connected
    assert result.connected["tryReconnectNums"] == 2
    assert result.connected["readTimeout"] == 5
    assert result.connected["writeTimeout"] == 7
    assert "keepAliveTime" not in result.connected


def test_create_dolphindb_session_uses_custom_keepalive_in_constructor() -> None:
    result = create_dolphindb_session(
        build_ddb_connection_config(
            "ddb://localhost:8848",
            session=DdbSessionOptions(keep_alive_time=45),
        ),
        module=KeywordModule(),
    )

    assert result.factory_kwargs["keepAliveTime"] == 45
    assert "keepAliveTime" not in result.connected


def test_create_dolphindb_session_supports_connect_keepalive_override() -> None:
    result = create_dolphindb_session(
        build_ddb_connection_config(
            "ddb://localhost:8848",
            session=DdbSessionOptions(keep_alive_time=45),
            connect=DdbConnectOptions(keep_alive_time=90),
        ),
        module=KeywordModule(),
    )

    assert result.factory_kwargs["keepAliveTime"] == 45
    assert result.connected["keepAliveTime"] == 90


def test_create_dolphindb_session_supports_explicit_high_availability_flag() -> None:
    result = create_dolphindb_session(
        build_ddb_connection_config(
            "ddb://localhost:8848",
            connect=DdbConnectOptions(high_availability=True),
        ),
        module=KeywordModule(),
    )

    assert result.connected["highAvailability"] is True
    assert "highAvailabilitySites" not in result.connected


def test_create_dolphindb_session_supports_explicit_reconnect_flag() -> None:
    result = create_dolphindb_session(
        build_ddb_connection_config(
            "ddb://localhost:8848",
            connect=DdbConnectOptions(reconnect=True),
        ),
        module=KeywordModule(),
    )

    assert result.connected["reconnect"] is True
    assert "tryReconnectNums" not in result.connected


def test_create_dolphindb_session_enables_reconnect_for_non_ha_retry_policy() -> None:
    result = create_dolphindb_session(
        build_ddb_connection_config(
            "ddb://localhost:8848",
            connect=DdbConnectOptions(try_reconnect_nums=2),
        ),
        module=KeywordModule(),
    )

    assert result.connected["reconnect"] is True
    assert result.connected["tryReconnectNums"] == 2


def test_create_dolphindb_session_rejects_special_connect_options_without_port() -> None:
    with pytest.raises(ValueError, match="explicit host:port"):
        create_dolphindb_session(
            build_ddb_connection_config(
                "ddb://localhost",
                connect=DdbConnectOptions(startup="go"),
            ),
            module=KeywordModule(),
        )


def test_create_dolphindb_session_accepts_endpoint_input() -> None:
    result = create_dolphindb_session(
        DdbEndpoint("ddb://localhost:8848", user="user"),
        module=KeywordModule(),
    )

    assert result.connected["host"] == "localhost"
    assert result.connected["port"] == 8848
    assert result.connected["userid"] == "user"
    assert "password" not in result.connected


def test_accepted_keyword_names_need_no_resolvable_annotations() -> None:
    if typing.TYPE_CHECKING:
        from decimal import Decimal

    def connect(host: str, *, timeout: Decimal | None = None) -> None:
        return None

    assert factory_module._accepted_keyword_names(connect) == ("host", "timeout")


def test_create_dolphindb_session_filters_unsupported_constructor_kwargs() -> None:
    class _PartialSession:
        def __init__(self, *, enableSSL: bool = False) -> None:  # noqa: N803
            self.factory_kwargs = {"enableSSL": enableSSL}

        def connect(self, **kwargs: object) -> None:
            self.connected = kwargs

    class _PartialModule:
        Session = _PartialSession

    result = create_dolphindb_session(
        build_ddb_connection_config(
            "ddb://localhost:8848",
            session=DdbSessionOptions(enable_ssl=True, show_output=False, python=True),
        ),
        module=_PartialModule(),
    )

    assert isinstance(result, _PartialSession)
    assert result.factory_kwargs == {"enableSSL": True}
    assert result.connected["host"] == "localhost"
