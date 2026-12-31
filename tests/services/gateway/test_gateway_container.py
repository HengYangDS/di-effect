"""Service test of the gateway service container image built from the workspace."""

# ============================================================================
# Imports
# ============================================================================

import json
import ssl
import urllib.error
import urllib.request

import pytest

from tests.services.conftest import GatewayStack

# ============================================================================
# Test Data
# ============================================================================

TABLES = "/tables?purpose=research&candidate=curated.bars&candidate=curated.secret"

# ============================================================================
# Tests
# ============================================================================


def test_the_gateway_container_serves_https_and_verifies_a_token(gateway: GatewayStack) -> None:
    context = ssl.create_default_context(cafile=str(gateway.certificate))
    with pytest.raises(urllib.error.HTTPError) as raised:
        urllib.request.urlopen(gateway.url + TABLES, timeout=10, context=context)
    assert raised.value.code == 401
    assert raised.value.headers["WWW-Authenticate"] == "Bearer"
    raised.value.close()
    request = urllib.request.Request(
        gateway.url + TABLES, headers={"Authorization": gateway.bearer}
    )
    with urllib.request.urlopen(request, timeout=10, context=context) as response:
        assert response.status == 200
        assert json.loads(response.read()) == {"tables": ["curated.bars"]}
