"""Tests for the append-only SQLite audit store and the service writing to it."""

# ============================================================================
# Imports
# ============================================================================

import json
import sqlite3
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest

from di_effect_governance.policy.audit import AuditEvent
from di_effect_governance.policy.audit import PinRef
from di_effect_governance.policy.audit import build_audit_record
from di_effect_governance.policy.audit_store import AuditStore
from di_effect_governance.policy.gateway_http.service import build_service
from di_effect_governance.policy.gateway_http.service import parse_args
from tests.unit.di_effect_governance.test_gateway_audit import ACTOR
from tests.unit.di_effect_governance.test_gateway_audit import KIND
from tests.unit.di_effect_governance.test_gateway_audit import VERSION
from tests.unit.di_effect_governance.test_gateway_audit import _policy
from tests.unit.di_effect_governance.test_gateway_edge import AUDIENCE
from tests.unit.di_effect_governance.test_gateway_edge import _key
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


def _read_record(decision: str, *, subject: str = "agent:research") -> AuditEvent:
    return build_audit_record(
        subject=subject,
        team="quant",
        actor="person:alice" if subject.startswith("agent:") else None,
        purpose="research",
        policy_version=VERSION,
        read_mode="pinned",
        input_pins=(PinRef("lake_restore", 7), PinRef("lake_core", 42)),
        action="read",
        resource_type="table",
        dataset_id="curated.bars",
        decision=decision,
        reason_code=None if decision == "allow" else "access_denied",
        event_id=f"evt-{decision}-{subject}",
    )


def _write_record() -> AuditEvent:
    return build_audit_record(
        subject="service_account:lake-writer",
        team="platform",
        actor=None,
        purpose="catalog_publication",
        policy_version=VERSION,
        input_pins=(),
        action="write",
        resource_type="catalog",
        dataset_id="lake_core",
        physical_binding="curated/bars/part.parquet",
        decision="allow",
        event_id="evt-write",
    )


# ============================================================================
# Tests
# ============================================================================


def test_records_are_stored_found_and_cannot_be_rewritten(tmp_path: Path) -> None:
    path = tmp_path / "audit.db"
    store = AuditStore(path)
    allow = _read_record("allow")
    deny = _read_record("deny", subject="person:bob")
    write = _write_record()
    for record in (allow, deny, write):
        store.record(record)
    assert store.find() == (allow, deny, write)
    assert store.find(team="quant") == (allow, deny)
    assert store.find(subject="person:bob", read_mode="pinned") == (deny,)
    assert store.find(read_mode="pinned") == (allow, deny)
    assert store.find(policy_version=VERSION) == (allow, deny, write)
    pins = (PinRef("lake_core", 42), PinRef("lake_restore", 7))
    assert store.find(pins=pins) == (allow, deny)
    assert store.find(pins=()) == (write,)
    assert store.find(actor="person:alice") == (allow,)
    assert store.find(team="platform") == (write,)
    assert AuditStore(path).find(team="platform") == (write,)
    with closing(sqlite3.connect(path)) as connection:
        for statement in (
            "UPDATE audit_events SET subject = 'x' WHERE event_id = 'evt-write'",
            "DELETE FROM audit_events WHERE event_id = 'evt-write'",
            (
                "INSERT OR REPLACE INTO audit_events (event_id, subject, team, purpose, "
                "action, resource_type, decision, policy_version) VALUES "
                "('evt-write', 'x', 'quant', 'research', 'read', 'table', 'allow', 'v1')"
            ),
        ):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                connection.execute(statement)
    path.chmod(0o444)
    try:
        with pytest.raises(OSError):
            store.record(_read_record("allow", subject="agent:other"))
    finally:
        path.chmod(0o644)
    with pytest.raises(OSError):
        AuditStore(tmp_path / "missing" / "audit.db")


def test_the_service_records_each_served_read_decision_in_the_audit_store(
    provider: _Provider, tmp_path: Path
) -> None:
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    policy_file = tmp_path / "policy.json"
    policy_file.write_text(json.dumps(_policy().to_payload()), encoding="utf-8")
    audit_db = tmp_path / "audit.db"
    service = build_service(
        parse_args(
            [
                "--issuer",
                provider.base,
                "--audience",
                AUDIENCE,
                "--policy",
                str(policy_file),
                "--audit-db",
                str(audit_db),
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
    assert isinstance(service.audit_sink, AuditStore)
    records = AuditStore(audit_db).find(team="quant", purpose="research", read_mode="final")
    assert [(record.decision, record.dataset_id) for record in records] == [
        ("allow", "curated.bars"),
        ("deny", "curated.risk"),
    ]
    assert all(record.policy_version == VERSION for record in records)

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
    sink = memory_service.audit_sink
    assert sink is not None
    assert [(record.decision, record.dataset_id) for record in sink.records] == [
        ("allow", "curated.bars")
    ]
