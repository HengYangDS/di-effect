"""Tests for applying the projected OpenMetadata team declarations through the REST API."""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Callable

import httpx
import pytest

from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.native_owners import openmetadata_teams
from di_effect_governance.policy.openmetadata_provisioning import OpenMetadataProvisioning
from di_effect_governance.policy.openmetadata_provisioning import apply_openmetadata_teams

# ============================================================================
# Private Helpers
# ============================================================================


def _policy() -> PolicyList:
    return PolicyList(
        version="2026-12-31.1",
        rules=(
            PolicyRule(
                rule_id="quant-reads",
                subject="agent:research",
                team="Quant Team",
                actions=("read",),
                resource="curated.bars",
            ),
            PolicyRule(
                rule_id="platform-reads",
                subject="agent:ops",
                team="platform",
                actions=("read",),
                resource="curated.bars",
            ),
        ),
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


def _teams_server() -> tuple[Callable[[httpx.Request], httpx.Response], list[str]]:
    created: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "PUT"
        assert request.url.path == "/api/v1/teams"
        body = json.loads(request.content)
        if body["name"] in created:
            return httpx.Response(200, json=dict(body, id="t-1", version=0.1))
        created.append(body["name"])
        return httpx.Response(201, json=dict(body, id="t-1", version=0.1))

    return handler, created


# ============================================================================
# Tests
# ============================================================================


def test_teams_are_created_and_a_rerun_reports_them_as_existing() -> None:
    teams = openmetadata_teams(_policy())
    handler, created = _teams_server()
    client, seen = _server(handler)

    first = apply_openmetadata_teams(client, teams)

    assert first == OpenMetadataProvisioning(
        created=("di-team-quant-team", "di-team-platform"),
        existing=(),
    )
    assert created == ["di-team-quant-team", "di-team-platform"]
    assert [json.loads(request.content) for request in seen] == [
        {"name": "di-team-quant-team", "displayName": "Quant Team", "teamType": "Group"},
        {"name": "di-team-platform", "displayName": "platform", "teamType": "Group"},
    ]

    seen.clear()
    second = apply_openmetadata_teams(client, teams)

    assert second == OpenMetadataProvisioning(
        created=(),
        existing=("di-team-quant-team", "di-team-platform"),
    )
    assert [json.loads(request.content) for request in seen] == [
        {"name": "di-team-quant-team", "displayName": "Quant Team", "teamType": "Group"},
        {"name": "di-team-platform", "displayName": "platform", "teamType": "Group"},
    ]


def test_an_unsafe_payload_is_refused_before_any_request() -> None:
    safe = {"name": "di-team-safe", "displayName": "Safe", "teamType": "Group"}
    unsafe = (
        {"name": "di-team-bad name", "displayName": "Bad", "teamType": "Group"},
        {"name": "Bad Name", "displayName": "Bad", "teamType": "Group"},
        {"name": "di-team-" + "a" * 40, "displayName": "Long", "teamType": "Group"},
        {"name": "di-team-empty", "displayName": "  ", "teamType": "Group"},
        {"name": "di-team-department", "displayName": "Dep", "teamType": "Department"},
        {"name": None, "displayName": "None", "teamType": "Group"},
        {"name": "di-team-no-display", "teamType": "Group"},
    )
    for payload in unsafe:
        client, seen = _server(lambda request: httpx.Response(201, json={}))
        with pytest.raises(ValueError):
            apply_openmetadata_teams(client, (payload,))
        assert seen == []
        with pytest.raises(ValueError):
            apply_openmetadata_teams(client, (safe, payload))
        assert seen == []


def test_a_refused_team_raises_with_the_servers_message() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"code": 400, "message": "Team name is invalid"})

    client, _ = _server(handler)
    teams = ({"name": "di-team-quant-team", "displayName": "Quant Team", "teamType": "Group"},)

    with pytest.raises(RuntimeError, match="Team name is invalid"):
        apply_openmetadata_teams(client, teams)


def test_a_refusal_midway_keeps_the_teams_already_applied() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        name = json.loads(request.content)["name"]
        seen.append(name)
        if name == "di-team-second":
            return httpx.Response(400, json={"code": 400, "message": "Invalid team"})
        return httpx.Response(201, json={"name": name})

    client, _ = _server(handler)
    teams = (
        {"name": "di-team-first", "displayName": "First", "teamType": "Group"},
        {"name": "di-team-second", "displayName": "Second", "teamType": "Group"},
        {"name": "di-team-third", "displayName": "Third", "teamType": "Group"},
    )

    with pytest.raises(RuntimeError, match="Invalid team"):
        apply_openmetadata_teams(client, teams)

    assert seen == ["di-team-first", "di-team-second"]


def test_an_unexpected_success_status_is_refused() -> None:
    client, _ = _server(lambda request: httpx.Response(302, headers={"Location": "/elsewhere"}))
    teams = ({"name": "di-team-quant", "displayName": "Quant", "teamType": "Group"},)

    with pytest.raises(RuntimeError, match="302"):
        apply_openmetadata_teams(client, teams)
