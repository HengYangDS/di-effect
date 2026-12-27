"""Tests for identity principals."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.identity.principals import Principal
from di_effect_governance.identity.principals import agent_principal


def test_an_agent_principal_carries_its_subject_and_actor() -> None:
    agent = agent_principal("agent:research", "person:alice", team="quant")
    assert agent.kind == "agent"
    assert agent.subject == "agent:research"
    assert agent.actor == "person:alice"
    assert agent.auth_method == "oidc"
    assert agent.to_payload() == {
        "kind": "agent",
        "subject": "agent:research",
        "team": "quant",
        "actor": "person:alice",
        "on_behalf_of": None,
        "auth_method": "oidc",
    }
    assert (
        agent_principal(
            "agent:research", "person:alice", team="quant", on_behalf_of="person:bob"
        ).on_behalf_of
        == "person:bob"
    )


def test_the_four_principal_kinds_validate_their_fields() -> None:
    for kind in ("person", "workload_run", "service_account"):
        principal = Principal(kind=kind, subject=f"{kind}:x", team="quant")
        assert principal.actor is None
        assert principal.on_behalf_of is None
    with pytest.raises(ValueError):
        Principal(kind="robot", subject="x", team="quant")
    with pytest.raises(ValueError):
        Principal(kind="agent", subject="agent:x", team="quant")
    with pytest.raises(ValueError):
        Principal(kind="agent", subject="agent:x", team="quant", actor="agent:x")
    with pytest.raises(ValueError):
        Principal(kind="person", subject="person:x", team="quant", actor="person:y")
    with pytest.raises(ValueError):
        Principal(kind="person", subject="person:x", team="quant", on_behalf_of="person:y")
    with pytest.raises(ValueError):
        Principal(kind="person", subject="person:x", team="quant", auth_method="password")
    with pytest.raises(ValueError):
        Principal(kind="person", subject="  ", team="quant")


def test_a_principal_requires_a_team() -> None:
    with pytest.raises(TypeError):
        Principal(kind="person", subject="person:x")  # type: ignore[call-arg]
    with pytest.raises(ValueError, match="team"):
        Principal(kind="person", subject="person:x", team="  ")
    with pytest.raises(TypeError):
        agent_principal("agent:research", "person:alice")  # type: ignore[call-arg]
    assert Principal(kind="service_account", subject="service_account:w", team="platform").team == (
        "platform"
    )
