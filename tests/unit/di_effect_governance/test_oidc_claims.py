"""Tests for the OIDC claim-to-principal mapping."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.identity.claims import ClaimContract
from di_effect_governance.identity.claims import principal_from_claims

KIND = "urn:di-effect:principal_kind"
TEAM = "urn:zitadel:iam:user:resourceowner:id"
ACTOR = "urn:di-effect:actor"
ON_BEHALF = "urn:di-effect:on_behalf_of"


def test_verified_claims_map_to_one_principal_and_one_team() -> None:
    for kind in ("person", "workload_run", "service_account"):
        principal = principal_from_claims({"sub": f"{kind}:x", KIND: kind, TEAM: "quant"})
        assert principal.kind == kind
        assert principal.subject == f"{kind}:x"
        assert principal.team == "quant"
        assert principal.actor is None
        assert principal.on_behalf_of is None
    agent = principal_from_claims(
        {
            "sub": "agent:research",
            KIND: "agent",
            TEAM: "quant",
            ACTOR: "person:alice",
            ON_BEHALF: "person:bob",
        }
    )
    assert (agent.kind, agent.subject, agent.team, agent.actor, agent.on_behalf_of) == (
        "agent",
        "agent:research",
        "quant",
        "person:alice",
        "person:bob",
    )
    contract = ClaimContract(
        subject_claim="preferred_username",
        team_claim="org",
        kind_claim="kind",
        actor_claim="act",
        on_behalf_of_claim="obo",
    )
    mapped = principal_from_claims(
        {"preferred_username": "alice", "org": "quant", "kind": "person"}, contract=contract
    )
    assert (mapped.kind, mapped.subject, mapped.team) == ("person", "alice", "quant")


def test_claims_without_a_team_or_with_an_invalid_agent_are_refused() -> None:
    with pytest.raises(ValueError, match="required"):
        principal_from_claims({"sub": "person:x", KIND: "person"})
    with pytest.raises(ValueError, match="non-empty"):
        principal_from_claims({"sub": "person:x", KIND: "person", TEAM: " "})
    with pytest.raises(ValueError, match="must be one of"):
        principal_from_claims({"sub": "x", KIND: "robot", TEAM: "quant"})
    with pytest.raises(ValueError, match="required"):
        principal_from_claims({"sub": "agent:x", TEAM: "quant"})
    with pytest.raises(ValueError, match="actor"):
        principal_from_claims({"sub": "agent:x", KIND: "agent", TEAM: "quant"})
    with pytest.raises(ValueError, match="differ"):
        principal_from_claims({"sub": "agent:x", KIND: "agent", TEAM: "quant", ACTOR: "agent:x"})
    with pytest.raises(ValueError, match="only an agent"):
        principal_from_claims({"sub": "person:x", KIND: "person", TEAM: "quant", ACTOR: "person:y"})
    with pytest.raises(ValueError, match="required"):
        principal_from_claims({KIND: "person", TEAM: "quant"})
    with pytest.raises(TypeError):
        principal_from_claims("not a mapping")  # type: ignore[arg-type]
