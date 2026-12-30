"""Tests for the gateway read audit: one closed audit record per read decision."""

# ============================================================================
# Imports
# ============================================================================

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

from di_effect_governance.identity.principals import Principal
from di_effect_governance.identity.principals import agent_principal
from di_effect_governance.policy.audit import AuditLog
from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.gateway import AccessDeniedError
from di_effect_governance.policy.gateway import AgentReadGateway
from di_effect_governance.policy.gateway_http.edge import GatewayEdge
from di_effect_governance.policy.gateway_http.service import build_service
from di_effect_governance.policy.gateway_http.service import parse_args
from tests.unit.di_effect_governance.test_gateway_edge import AUDIENCE
from tests.unit.di_effect_governance.test_gateway_edge import _call
from tests.unit.di_effect_governance.test_gateway_edge import _key
from tests.unit.di_effect_governance.test_gateway_edge import _Provider
from tests.unit.di_effect_governance.test_gateway_edge import _token

# ============================================================================
# Test Data
# ============================================================================

VERSION = "2026-12-30.1"
KIND = "urn:di-effect:principal_kind"
ACTOR = "urn:di-effect:actor"


def _policy() -> PolicyList:
    return PolicyList(
        version=VERSION,
        rules=(
            PolicyRule(
                rule_id="quant-reads-bars",
                subject="agent:research",
                team="quant",
                actions=("discover", "read"),
                resource="curated.bars",
                conditions={"purpose": "research"},
            ),
            PolicyRule(
                rule_id="other-team-reads-bars",
                subject="agent:research",
                team="risk",
                actions=("read",),
                resource="curated.risk",
                conditions={"purpose": "research"},
            ),
        ),
    )


def _agent() -> Principal:
    return agent_principal("agent:research", "person:alice", team="quant")


@pytest.fixture
def provider() -> Iterator[_Provider]:
    server = _Provider()
    yield server
    server.close()


# ============================================================================
# Tests
# ============================================================================


def test_an_admitted_read_is_recorded_with_identity_purpose_mode_policy_version_and_rule() -> None:
    log = AuditLog()
    gateway = AgentReadGateway(_policy(), audit=log)
    admitted = gateway.read(_agent(), table="curated.bars", purpose="research", read_mode="pinned")
    assert admitted.table == "curated.bars"
    assert len(log.records) == 1
    (record,) = log.find(team="quant", purpose="research", read_mode="pinned")
    assert record.decision == "allow"
    assert record.subject == "agent:research"
    assert record.team == "quant"
    assert record.actor == "person:alice"
    assert record.acting_on_behalf_of is None
    assert record.auth_method == "oidc"
    assert record.action == "read"
    assert record.resource_type == "table"
    assert record.dataset_id == "curated.bars"
    assert record.policy_version == VERSION
    assert record.matched_rule_id == "quant-reads-bars"
    assert record.reason_code is None
    assert record.input_pins == ()
    assert log.find(subject="agent:research", policy_version=VERSION) == (record,)
    assert log.find(team="risk") == ()


def test_a_refused_read_is_recorded_with_its_reason_code() -> None:
    log = AuditLog()
    gateway = AgentReadGateway(_policy(), audit=log)
    with pytest.raises(AccessDeniedError, match="direct bucket"):
        gateway.read(
            _agent(),
            table="curated.bars",
            purpose="research",
            direct_bucket_uri="s3://lake/curated/bars",
        )
    with pytest.raises(AccessDeniedError, match="may not read"):
        gateway.read(_agent(), table="curated.risk", purpose="research")
    assert [(record.decision, record.reason_code, record.dataset_id) for record in log.records] == [
        ("deny", "direct_bucket_read", "curated.bars"),
        ("deny", "access_denied", "curated.risk"),
    ]
    assert {record.team for record in log.records} == {"quant"}
    assert all(record.matched_rule_id is None for record in log.records)
    assert all(record.policy_version == VERSION for record in log.records)


def test_a_malformed_request_records_nothing_and_a_failed_log_write_refuses_the_read(
    tmp_path: Path,
) -> None:
    log = AuditLog()
    gateway = AgentReadGateway(_policy(), audit=log)
    with pytest.raises(ValueError, match="read_mode"):
        gateway.read(_agent(), table="curated.bars", purpose="research", read_mode="latest")
    with pytest.raises(ValueError, match="table"):
        gateway.read(_agent(), table="  ", purpose="research")
    with pytest.raises(ValueError, match="purpose"):
        gateway.read(_agent(), table="curated.bars", purpose="")
    assert log.records == ()
    unwritable = AuditLog(path=tmp_path / "missing" / "audit.jsonl")
    failing = AgentReadGateway(_policy(), audit=unwritable)
    with pytest.raises(OSError):
        failing.read(_agent(), table="curated.bars", purpose="research")
    assert unwritable.records == ()


def test_the_service_records_each_served_read_decision_and_appends_it_to_the_audit_file(
    provider: _Provider, tmp_path: Path
) -> None:
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    policy_file = tmp_path / "policy.json"
    policy_file.write_text(json.dumps(_policy().to_payload()), encoding="utf-8")
    audit_file = tmp_path / "audit.jsonl"
    service = build_service(
        parse_args(
            [
                "--issuer",
                provider.base,
                "--audience",
                AUDIENCE,
                "--policy",
                str(policy_file),
                "--audit-log",
                str(audit_file),
                "--port",
                "0",
            ]
        )
    )
    server = service.server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        bearer = "Bearer " + _token(
            private,
            "key-1",
            provider.base,
            sub="agent:research",
            **{KIND: "agent", ACTOR: "person:alice"},
        )
        for table in ("curated.bars", "curated.risk"):
            request = urllib.request.Request(
                base + "/read",
                data=json.dumps({"table": table, "purpose": "research"}).encode("utf-8"),
                headers={"Authorization": bearer, "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=10) as response:
                    assert response.status == 200
            except urllib.error.HTTPError as error:
                assert error.code == 403
                error.close()
    finally:
        server.shutdown()
        server.server_close()
    assert service.audit_log is not None
    assert service.audit_log.records == ()
    lines = [json.loads(line) for line in audit_file.read_text(encoding="utf-8").splitlines()]
    assert [(line["decision"], line["dataset_id"]) for line in lines] == [
        ("allow", "curated.bars"),
        ("deny", "curated.risk"),
    ]
    assert all(line["team"] == "quant" for line in lines)
    assert all(line["policy_version"] == VERSION for line in lines)

    memory_service = build_service(
        parse_args(
            [
                "--issuer",
                provider.base,
                "--audience",
                AUDIENCE,
                "--policy",
                str(policy_file),
                "--port",
                "0",
            ]
        )
    )
    server = memory_service.server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        request = urllib.request.Request(
            base + "/read",
            data=json.dumps({"table": "curated.bars", "purpose": "research"}).encode("utf-8"),
            headers={"Authorization": bearer, "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            assert response.status == 200
    finally:
        server.shutdown()
        server.server_close()
    assert memory_service.audit_log is not None
    assert [
        (record.decision, record.dataset_id) for record in memory_service.audit_log.records
    ] == [("allow", "curated.bars")]


def test_the_edge_answers_503_when_the_audit_record_cannot_be_written(
    provider: _Provider, tmp_path: Path
) -> None:
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    edge = GatewayEdge(
        issuer=provider.base,
        audience=AUDIENCE,
        gateway=AgentReadGateway(_policy(), audit=AuditLog(path=tmp_path / "missing" / "log")),
    )
    bearer = "Bearer " + _token(
        private,
        "key-1",
        provider.base,
        sub="agent:research",
        **{KIND: "agent", ACTOR: "person:alice"},
    )
    status, _, body = _call(
        edge,
        "POST",
        "/read",
        body=json.dumps({"table": "curated.bars", "purpose": "research"}),
        authorization=bearer,
    )
    assert status == "503 Service Unavailable"
    assert body == {"error": "audit_unavailable"}
