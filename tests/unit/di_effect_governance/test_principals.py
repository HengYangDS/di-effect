"""Tests for identity principals."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.identity.principals import Principal
from di_effect_governance.identity.principals import agent_principal


def test_an_agent_principal_carries_its_subject_and_actor() -> None:
    agent = agent_principal("agent:research", "person:alice")
    assert agent.kind == "agent"
    assert agent.subject == "agent:research"
    assert agent.actor == "person:alice"
    assert agent.auth_method == "oidc"
    assert agent.to_payload() == {
        "kind": "agent",
        "subject": "agent:research",
        "actor": "person:alice",
        "on_behalf_of": None,
        "auth_method": "oidc",
    }
    assert (
        agent_principal("agent:research", "person:alice", on_behalf_of="person:bob").on_behalf_of
        == "person:bob"
    )


def test_the_four_principal_kinds_validate_their_fields() -> None:
    for kind in ("person", "workload_run", "service_account"):
        principal = Principal(kind=kind, subject=f"{kind}:x")
        assert principal.actor is None
        assert principal.on_behalf_of is None
    with pytest.raises(ValueError):
        Principal(kind="robot", subject="x")
    with pytest.raises(ValueError):
        Principal(kind="agent", subject="agent:x")
    with pytest.raises(ValueError):
        Principal(kind="agent", subject="agent:x", actor="agent:x")
    with pytest.raises(ValueError):
        Principal(kind="person", subject="person:x", actor="person:y")
    with pytest.raises(ValueError):
        Principal(kind="person", subject="person:x", on_behalf_of="person:y")
    with pytest.raises(ValueError):
        Principal(kind="person", subject="person:x", auth_method="password")
    with pytest.raises(ValueError):
        Principal(kind="person", subject="  ")
