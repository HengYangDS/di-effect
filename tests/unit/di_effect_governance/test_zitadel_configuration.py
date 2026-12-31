"""Tests for applying a Zitadel configuration declaration through the HTTP APIs."""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Callable

import httpx
import pytest

from di_effect_governance.policy.zitadel_configuration import ZitadelApp
from di_effect_governance.policy.zitadel_configuration import ZitadelConfiguration
from di_effect_governance.policy.zitadel_configuration import ZitadelExecution
from di_effect_governance.policy.zitadel_configuration import ZitadelTarget
from di_effect_governance.policy.zitadel_configuration import apply_zitadel_configuration

# ============================================================================
# Private Helpers
# ============================================================================

PROJECT_ID = "p-1"
TARGET_ID = "t-1"


def _client(
    handler: Callable[[httpx.Request], httpx.Response],
) -> tuple[httpx.Client, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    return httpx.Client(base_url="http://zitadel.test", transport=httpx.MockTransport(record)), seen


def _zitadel() -> tuple[Callable[[httpx.Request], httpx.Response], dict[str, object]]:
    state: dict[str, object] = {
        "orgs": set(),
        "project": False,
        "app": False,
        "target": False,
        "creates": [],
        "searches": [],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        body = json.loads(request.content or b"{}")
        if path.endswith(("_search", "/search")):
            state["searches"].append((path, body))
        elif request.method == "POST":
            state["creates"].append((path, body))
        if path == "/admin/v1/orgs/_search":
            name = body["queries"][0]["nameQuery"]["name"]
            found = [{"id": f"o-{name}"}] if name in state["orgs"] else []
            return httpx.Response(200, json={"result": found})
        if path == "/management/v1/orgs":
            state["orgs"].add(body["name"])
            return httpx.Response(200, json={"id": f"o-{body['name']}"})
        if path == "/management/v1/projects/_search":
            return httpx.Response(
                200, json={"result": [{"id": PROJECT_ID}] if state["project"] else []}
            )
        if path == "/management/v1/projects":
            state["project"] = True
            return httpx.Response(200, json={"id": PROJECT_ID})
        if path == f"/management/v1/projects/{PROJECT_ID}/apps/_search":
            return httpx.Response(200, json={"result": [{"id": "a-1"}] if state["app"] else []})
        if path == f"/management/v1/projects/{PROJECT_ID}/apps/oidc":
            state["app"] = True
            return httpx.Response(200, json={"appId": "a-1", "clientId": "c-1"})
        if path == "/v2/actions/targets/search":
            return httpx.Response(
                200, json={"targets": [{"id": TARGET_ID}] if state["target"] else []}
            )
        if path == "/v2/actions/targets":
            state["target"] = True
            return httpx.Response(200, json={"id": TARGET_ID})
        if path == "/v2/actions/executions":
            assert request.method == "PUT"
            return httpx.Response(200, json={"setDate": "2026-12-31T00:00:00Z"})
        raise AssertionError(f"unexpected request {request.method} {path}")

    return handler, state


def _is_search(request: httpx.Request) -> bool:
    return request.url.path.endswith("_search") or request.url.path.endswith("/search")


def _declaration() -> dict[str, object]:
    return {
        "organizations": ["team-a", "team-b"],
        "project": "di-effect",
        "app": ZitadelApp(name="di-effect-gateway", redirect_uris=("https://gw.test/callback",)),
        "target": ZitadelTarget(name="di-effect-claims", endpoint="https://claims.test/webhook"),
        "execution": ZitadelExecution(function="preaccesstoken", target="di-effect-claims"),
    }


# ============================================================================
# Tests
# ============================================================================


def test_first_application_creates_and_a_repeat_finds_the_resources() -> None:
    handler, state = _zitadel()
    client, seen = _client(handler)
    first = apply_zitadel_configuration(client, **_declaration())
    assert state["creates"] == [
        ("/management/v1/orgs", {"name": "team-a", "description": "team-a"}),
        ("/management/v1/orgs", {"name": "team-b", "description": "team-b"}),
        ("/management/v1/projects", {"name": "di-effect"}),
        (
            f"/management/v1/projects/{PROJECT_ID}/apps/oidc",
            {
                "name": "di-effect-gateway",
                "redirectUris": ["https://gw.test/callback"],
                "responseTypes": ["OIDC_RESPONSE_TYPE_CODE"],
                "grantTypes": ["OIDC_GRANT_TYPE_AUTHORIZATION_CODE"],
                "appType": "OIDC_APP_TYPE_WEB",
                "authMethodType": "OIDC_AUTH_METHOD_TYPE_BASIC",
                "version": "OIDC_VERSION_1_0",
                "accessTokenType": "OIDC_TOKEN_TYPE_JWT",
            },
        ),
        (
            "/v2/actions/targets",
            {
                "name": "di-effect-claims",
                "restCall": {"interruptOnError": True},
                "endpoint": "https://claims.test/webhook",
                "timeout": "10s",
                "payloadType": "PAYLOAD_TYPE_JSON",
            },
        ),
    ]
    assert (
        "/v2/actions/targets/search",
        {
            "filters": [
                {
                    "targetNameFilter": {
                        "targetName": "di-effect-claims",
                        "method": "TEXT_FILTER_METHOD_EQUALS",
                    }
                }
            ]
        },
    ) in state["searches"]
    assert first == ZitadelConfiguration(
        created=(
            "organization:team-a",
            "organization:team-b",
            "project:di-effect",
            "app:di-effect-gateway",
            "target:di-effect-claims",
        ),
        existing=(),
        execution_targets=(TARGET_ID,),
    )
    assert {key: state[key] for key in ("orgs", "project", "app", "target")} == {
        "orgs": {"team-a", "team-b"},
        "project": True,
        "app": True,
        "target": True,
    }
    puts = [request for request in seen if request.method == "PUT"]
    assert [json.loads(request.content) for request in puts] == [
        {"condition": {"function": {"name": "preaccesstoken"}}, "targets": [TARGET_ID]}
    ]
    creates_first = [
        request for request in seen if request.method == "POST" and not _is_search(request)
    ]
    assert len(creates_first) == 5
    seen.clear()
    state["creates"] = []
    second = apply_zitadel_configuration(client, **_declaration())
    assert second == ZitadelConfiguration(
        created=(),
        existing=(
            "organization:team-a",
            "organization:team-b",
            "project:di-effect",
            "app:di-effect-gateway",
            "target:di-effect-claims",
        ),
        execution_targets=(TARGET_ID,),
    )
    assert state["creates"] == []
    puts_second = [json.loads(request.content) for request in seen if request.method == "PUT"]
    assert puts_second == [
        {"condition": {"function": {"name": "preaccesstoken"}}, "targets": [TARGET_ID]}
    ]
    assert [
        request for request in seen if request.method == "POST" and not _is_search(request)
    ] == []


def test_an_invalid_declaration_is_refused_before_any_request() -> None:
    handler, _ = _zitadel()
    client, seen = _client(handler)
    bad_values: list[dict[str, object]] = [
        {"organizations": [" "]},
        {"organizations": ["team-a\n"]},
        {"project": ""},
        {"project": "di-effect "},
        {"app": ZitadelApp(name="app", redirect_uris=())},
        {"app": ZitadelApp(name="app", redirect_uris=("ftp://x",))},
        {"app": ZitadelApp(name="app", redirect_uris=("https://x\n",))},
        {"target": ZitadelTarget(name="t", endpoint="not-a-url")},
        {"target": ZitadelTarget(name="t", endpoint="https://x\n")},
        {"target": ZitadelTarget(name="t", endpoint="https://x", timeout="")},
        {"execution": ZitadelExecution(function="preaccesstoken", target="another")},
        {"execution": ZitadelExecution(function=" ", target="di-effect-claims")},
    ]
    for bad in bad_values:
        with pytest.raises(ValueError):
            apply_zitadel_configuration(client, **(_declaration() | bad))
    bad_types: list[dict[str, object]] = [
        {"project": 123},
        {"organizations": [123]},
        {"app": ZitadelApp(name=123, redirect_uris=("https://x",))},
        {"target": ZitadelTarget(name=123, endpoint="https://x")},
        {"target": ZitadelTarget(name="t", endpoint="https://x", timeout=5)},
        {"target": ZitadelTarget(name="t", endpoint="https://x", interrupt_on_error=1)},
        {"execution": ZitadelExecution(function="preaccesstoken", target=123)},
    ]
    for bad in bad_types:
        with pytest.raises(TypeError):
            apply_zitadel_configuration(client, **(_declaration() | bad))
    assert seen == []


def test_an_unexpected_answer_raises_runtime_error() -> None:
    def failing(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="server error")

    client, _ = _client(failing)
    with pytest.raises(RuntimeError, match="organization search answered 500"):
        apply_zitadel_configuration(client, **_declaration())


def test_a_search_that_omits_its_result_list_finds_nothing() -> None:
    """Zitadel omits an empty repeated field, so a missing list means no match."""

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/admin/v1/orgs/_search":
            return httpx.Response(200, json={"details": {"totalResult": "0"}})
        if path == "/management/v1/orgs":
            return httpx.Response(200, json={"id": "o-1"})
        if path == "/management/v1/projects/_search":
            return httpx.Response(200, json={})
        if path == "/management/v1/projects":
            return httpx.Response(200, json={"id": PROJECT_ID})
        if path == f"/management/v1/projects/{PROJECT_ID}/apps/_search":
            return httpx.Response(200, json={"result": None})
        if path == f"/management/v1/projects/{PROJECT_ID}/apps/oidc":
            return httpx.Response(200, json={"appId": "a-1"})
        if path == "/v2/actions/targets/search":
            return httpx.Response(200, json={"details": {"totalResult": "0"}})
        if path == "/v2/actions/targets":
            return httpx.Response(200, json={"id": TARGET_ID})
        if path == "/v2/actions/executions":
            return httpx.Response(200, json={"setDate": "2026-12-31T00:00:00Z"})
        raise AssertionError(f"unexpected request {request.method} {path}")

    client, _ = _client(handler)
    result = apply_zitadel_configuration(
        client,
        organizations=("team-a",),
        project="di-effect",
        app=ZitadelApp(name="di-effect-gateway", redirect_uris=("https://gw.test/callback",)),
        target=ZitadelTarget(name="di-effect-claims", endpoint="https://claims.test/webhook"),
        execution=ZitadelExecution(function="preaccesstoken", target="di-effect-claims"),
    )
    assert result.created == (
        "organization:team-a",
        "project:di-effect",
        "app:di-effect-gateway",
        "target:di-effect-claims",
    )
