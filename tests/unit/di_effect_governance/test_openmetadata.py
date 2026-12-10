"""Tests for OpenMetadata table registration over REST."""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Callable

import httpx
import pytest

from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import CatalogEntry
from di_effect_governance.catalog.openmetadata import build_openmetadata_table_request
from di_effect_governance.catalog.openmetadata import openmetadata_client
from di_effect_governance.catalog.openmetadata import openmetadata_table_fqn
from di_effect_governance.catalog.openmetadata import register_openmetadata_table

# ============================================================================
# Test Data
# ============================================================================

SCHEMA_FQN = "warehouse.market.daily"
FIELDS = [{"name": "trade_date", "type": "date"}, {"name": "close", "type": "double"}]

# ============================================================================
# Private Helpers
# ============================================================================


def _entry(
    *,
    owner: str | None = "data-steward",
    fields: list[dict[str, str]] | None = FIELDS,
    metadata: dict[str, object] | None = None,
) -> CatalogEntry:
    asset = DataAssetRef(name="bars", owner=owner, tags=("Region.cn",))
    schema = {"fields": fields} if fields is not None else None
    return CatalogEntry(
        asset=asset, description="Daily bars.", schema=schema, metadata=metadata or {}
    )


def _server(
    handler: Callable[[httpx.Request], httpx.Response],
) -> tuple[httpx.Client, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    client = httpx.Client(base_url="http://om.test/api", transport=httpx.MockTransport(record))
    return client, seen


def _catalog_server(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/api/v1/users/name/data-steward":
        return httpx.Response(200, json={"id": "u-1", "name": "data-steward"})
    if request.url.path.startswith("/api/v1/users/name/"):
        return httpx.Response(404, json={"message": "user not found"})
    if request.url.path == "/api/v1/teams/name/Platform":
        return httpx.Response(200, json={"id": "t-1", "name": "Platform"})
    if request.url.path.startswith("/api/v1/teams/name/"):
        return httpx.Response(404, json={"message": "team not found"})
    if request.url.path == "/api/v1/tables" and request.method == "PUT":
        body = json.loads(request.content)
        return httpx.Response(201, json={**body, "fullyQualifiedName": f"{SCHEMA_FQN}.bars"})
    return httpx.Response(500, json={"message": "unexpected"})


# ============================================================================
# Tests
# ============================================================================


def test_openmetadata_table_fqn() -> None:
    assert openmetadata_table_fqn("warehouse", "market", "daily", "bars") == (
        "warehouse.market.daily.bars"
    )


def test_the_request_is_the_create_table_request_of_the_server() -> None:
    entry = _entry(metadata={"tier": "gold", "domain": "Finance"})

    request = build_openmetadata_table_request(
        entry, schema_fqn=SCHEMA_FQN, owners=[{"id": "u-1", "type": "user"}]
    )

    assert request == {
        "name": "bars",
        "databaseSchema": SCHEMA_FQN,
        "columns": [
            {"name": "trade_date", "dataType": "DATE"},
            {"name": "close", "dataType": "DOUBLE"},
        ],
        "description": "Daily bars.",
        "owners": [{"id": "u-1", "type": "user"}],
        "tags": [
            {
                "tagFQN": tag,
                "labelType": "Manual",
                "source": "Classification",
                "state": "Confirmed",
            }
            for tag in ("Region.cn", "Tier.Tier1")
        ],
        "domains": ["Finance"],
    }


def test_a_tier_maps_to_its_tier_tag() -> None:
    request = build_openmetadata_table_request(
        _entry(metadata={"tier": "silver", "domain": "Finance"}), schema_fqn=SCHEMA_FQN
    )

    assert [tag["tagFQN"] for tag in request["tags"]] == ["Region.cn", "Tier.Tier2"]
    assert request["domains"] == ["Finance"]
    assert "owners" not in request


def test_an_entry_without_a_domain_sends_none() -> None:
    request = build_openmetadata_table_request(
        _entry(metadata={"tier": "silver"}), schema_fqn=SCHEMA_FQN
    )

    assert "domains" not in request


@pytest.mark.parametrize(
    ("entry", "match"),
    [
        (_entry(fields=None), "no typed fields"),
        (_entry(fields=[{"name": "close", "type": "float128"}]), "float128"),
        (_entry(metadata={"tier": "platinum"}), "platinum"),
    ],
)
def test_an_entry_the_server_cannot_take_is_refused(entry: CatalogEntry, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        build_openmetadata_table_request(entry, schema_fqn=SCHEMA_FQN)


@pytest.mark.parametrize(
    ("entry", "match"),
    [
        (_entry(owner=None, fields=None), "no typed fields"),
        (_entry(owner=None, metadata={"tier": "platinum"}), "platinum"),
    ],
)
def test_a_refused_entry_sends_nothing(entry: CatalogEntry, match: str) -> None:
    client, seen = _server(_catalog_server)

    with pytest.raises(ValueError, match=match):
        register_openmetadata_table(client, entry, schema_fqn=SCHEMA_FQN)

    assert seen == []


def test_register_resolves_the_owner_and_puts_the_table() -> None:
    client, seen = _server(_catalog_server)

    table = register_openmetadata_table(client, _entry(), schema_fqn=SCHEMA_FQN)

    assert table["fullyQualifiedName"] == f"{SCHEMA_FQN}.bars"
    assert [(r.method, r.url.path) for r in seen] == [
        ("GET", "/api/v1/users/name/data-steward"),
        ("PUT", "/api/v1/tables"),
    ]
    assert json.loads(seen[-1].content)["owners"] == [{"id": "u-1", "type": "user"}]


def test_an_owner_that_is_a_team_is_found_after_the_users() -> None:
    client, seen = _server(_catalog_server)

    register_openmetadata_table(client, _entry(owner="Platform"), schema_fqn=SCHEMA_FQN)

    assert json.loads(seen[-1].content)["owners"] == [{"id": "t-1", "type": "team"}]


def test_an_unknown_owner_is_refused_before_the_table() -> None:
    client, seen = _server(_catalog_server)

    with pytest.raises(ValueError, match="no user or team named 'nobody'"):
        register_openmetadata_table(client, _entry(owner="nobody"), schema_fqn=SCHEMA_FQN)

    assert all(request.method == "GET" for request in seen)


def test_a_refusal_of_the_server_is_raised_with_its_message() -> None:
    client, _ = _server(
        lambda _: httpx.Response(400, json={"message": "columns must not be empty"})
    )

    with pytest.raises(RuntimeError, match="400 to PUT /api/v1/tables: columns must not be empty"):
        register_openmetadata_table(client, _entry(owner=None), schema_fqn=SCHEMA_FQN)


def test_the_client_carries_the_base_url_and_the_bot_token() -> None:
    with openmetadata_client("http://om.test/", "bot-token") as client:
        assert str(client.base_url) == "http://om.test/api/"
        assert client.headers["Authorization"] == "Bearer bot-token"


def test_an_error_body_without_a_message_is_raised_with_its_text() -> None:
    client, _ = _server(lambda _: httpx.Response(500, json=["broken"]))

    with pytest.raises(RuntimeError, match=r'500 to PUT /api/v1/tables: \["broken"\]'):
        register_openmetadata_table(client, _entry(owner=None), schema_fqn=SCHEMA_FQN)


def test_an_answer_that_is_no_json_object_is_refused() -> None:
    client, _ = _server(lambda _: httpx.Response(200, json=["not", "a", "table"]))

    with pytest.raises(TypeError, match="no JSON object"):
        register_openmetadata_table(client, _entry(owner=None), schema_fqn=SCHEMA_FQN)


def test_an_empty_answer_is_an_empty_table() -> None:
    client, _ = _server(lambda _: httpx.Response(204))

    assert register_openmetadata_table(client, _entry(owner=None), schema_fqn=SCHEMA_FQN) == {}
