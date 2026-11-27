"""Service tests of the quant daily example's MySQL connection against the integration stack."""

# ============================================================================
# Imports
# ============================================================================

import socket
from collections.abc import Mapping

import pytest

from examples.data_platform.quant._daily_factor_pipeline.constants import ENV_REQUIRED_MYSQL
from examples.data_platform.quant._daily_factor_pipeline.mysql import _connect_mysql_from_env

# ============================================================================
# Test Data
# ============================================================================

STACK_UP = (
    "docker compose --env-file tools/integration/integration.env"
    " -f tools/integration/docker-compose.integration.yml up -d --wait"
)

# ============================================================================
# Tests
# ============================================================================


def test_example_falls_back_to_the_stack_env_file(
    integration_stack: Mapping[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Only the port stays in the environment; host, user, password and database must come from
    # the env file the stack was started with.
    for name in ENV_REQUIRED_MYSQL:
        monkeypatch.delenv(name)

    connection = _connect_mysql_from_env()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT DATABASE(), SUBSTRING_INDEX(CURRENT_USER(), '@', 1)")
            row = cursor.fetchone()
    finally:
        connection.close()

    assert row == (
        integration_stack["DI_EFFECT_IT_MYSQL_DATABASE"],
        integration_stack["DI_EFFECT_IT_MYSQL_USER"],
    )


@pytest.mark.usefixtures("integration_stack")
def test_example_names_the_stack_when_mysql_is_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        closed_port = sock.getsockname()[1]
    monkeypatch.setenv("DI_EFFECT_IT_MYSQL_PORT", str(closed_port))

    with pytest.raises(RuntimeError) as caught:
        _connect_mysql_from_env()

    message = str(caught.value)
    assert "tools/integration/docker-compose.integration.yml" in message
    assert STACK_UP in message
    assert f"127.0.0.1:{closed_port}" in message
