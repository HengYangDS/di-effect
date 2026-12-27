"""Tests for the runnable gateway service."""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.gateway_service import GatewayService
from di_effect_governance.policy.gateway_service import build_service
from di_effect_governance.policy.gateway_service import parse_args
from tests.unit.di_effect_governance.test_gateway_edge import AUDIENCE
from tests.unit.di_effect_governance.test_gateway_edge import _key
from tests.unit.di_effect_governance.test_gateway_edge import _policy
from tests.unit.di_effect_governance.test_gateway_edge import _Provider
from tests.unit.di_effect_governance.test_gateway_edge import _token

# ============================================================================
# Private Helpers
# ============================================================================


@pytest.fixture
def provider() -> Iterator[_Provider]:
    server = _Provider()
    yield server
    server.close()


def _policy_file(tmp_path: Path) -> Path:
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(_policy().to_payload()), encoding="utf-8")
    return path


def _args(provider: _Provider, policy_file: Path, *extra: str) -> list[str]:
    return [
        "--issuer",
        provider.base,
        "--audience",
        AUDIENCE,
        "--policy",
        str(policy_file),
        *extra,
    ]


# ============================================================================
# Tests
# ============================================================================


def test_a_policy_list_round_trips_through_its_payload_and_refuses_bad_payloads() -> None:
    policy = _policy()
    assert PolicyList.from_payload(policy.to_payload()) == policy
    rule = policy.rules[0].to_payload()
    with pytest.raises(ValueError, match="unknown policy list key"):
        PolicyList.from_payload({"version": "v", "rules": (), "extra": 1})
    with pytest.raises(ValueError, match="unknown policy rule key"):
        PolicyList.from_payload({"version": "v", "rules": ({**rule, "extra": 1},)})
    with pytest.raises(TypeError):
        PolicyList.from_payload({"version": "v", "rules": "not-a-list"})
    with pytest.raises(TypeError):
        PolicyList.from_payload({"version": "v", "rules": ({**rule, "actions": "read"},)})


def test_the_service_serves_http_requests_on_a_real_socket(
    provider: _Provider, tmp_path: Path
) -> None:
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    service = build_service(parse_args(_args(provider, _policy_file(tmp_path), "--port", "0")))
    server = service.server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        bearer = "Bearer " + _token(private, "key-1", provider.base)
        request = urllib.request.Request(
            base + "/tables?purpose=research&candidate=curated.bars&candidate=curated.secret",
            headers={"Authorization": bearer},
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            assert response.status == 200
            assert json.loads(response.read()) == {"tables": ["curated.bars"]}
        with pytest.raises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(base + "/tables?purpose=research", timeout=10)
        assert raised.value.code == 401
        raised.value.close()
    finally:
        server.shutdown()
        server.server_close()


def test_the_module_entrypoint_runs_as_a_process_and_answers_over_http(
    provider: _Provider, tmp_path: Path
) -> None:
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "di_effect_governance.policy.gateway_service",
            *_args(provider, _policy_file(tmp_path), "--port", "0"),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert process.stdout is not None
        listening = json.loads(process.stdout.readline())["listening"]
        request = urllib.request.Request(
            f"{listening}/tables?purpose=research&candidate=curated.bars",
            headers={"Authorization": "Bearer " + _token(private, "key-1", provider.base)},
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            assert response.status == 200
            assert json.loads(response.read()) == {"tables": ["curated.bars"]}
    finally:
        process.terminate()
        process.wait(timeout=10)


def test_invalid_service_configuration_is_refused(provider: _Provider, tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"version": "v", "rules": (), "extra": 1}), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown policy list key"):
        build_service(parse_args(_args(provider, bad)))
    not_object = tmp_path / "list.json"
    not_object.write_text("[]", encoding="utf-8")
    with pytest.raises(TypeError, match="JSON object"):
        build_service(parse_args(_args(provider, not_object)))
    service = build_service(parse_args(_args(provider, _policy_file(tmp_path))))
    with pytest.raises(ValueError):
        GatewayService(edge=service.edge, port=70000)
    with pytest.raises(ValueError):
        GatewayService(edge=service.edge, port=True)
    with pytest.raises(ValueError):
        GatewayService(edge=service.edge, host="")
