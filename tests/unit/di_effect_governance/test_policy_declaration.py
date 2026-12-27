"""Tests for the declarative policy list and its compilation to native grants."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.policy.declaration import ACTIONS
from di_effect_governance.policy.declaration import NATIVE_OWNERS
from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.declaration import compile_grants


def _policy() -> PolicyList:
    return PolicyList(
        version="2026-12-22.1",
        rules=(
            PolicyRule(
                rule_id="researcher-reads-curated",
                subject="agent:research",
                team="quant",
                actions=("discover", "read"),
                resource="curated.bars",
                conditions={"purpose": "research", "region": "cn"},
                obligations=("mask_personal",),
            ),
            PolicyRule(
                rule_id="writer-loads-curated",
                subject="service_account:controlled-writer",
                team="platform",
                actions=("write",),
                resource="curated",
                conditions={"purpose": "ingest"},
            ),
        ),
    )


def test_every_native_owner_gets_the_same_grants_as_the_policy_list() -> None:
    policy = _policy()
    grants = compile_grants(policy)
    expected = {
        (rule.rule_id, rule.subject, rule.team, action, rule.resource)
        for rule in policy.rules
        for action in rule.actions
    }
    assert set(grants.by_owner) == set(NATIVE_OWNERS)
    for owner in NATIVE_OWNERS:
        owner_grants = grants.for_owner(owner)
        assert {
            (g.rule_id, g.subject, g.team, g.action, g.resource) for g in owner_grants
        } == expected
        assert all(g.owner == owner for g in owner_grants)
    reader = [g for g in grants.for_owner("gateway") if g.rule_id == "researcher-reads-curated"]
    assert {g.action for g in reader} == {"discover", "read"}
    assert all(g.conditions == {"purpose": "research", "region": "cn"} for g in reader)
    assert all(g.obligations == ("mask_personal",) for g in reader)
    assert grants.version == "2026-12-22.1"
    assert len(grants.for_owner("unknown")) == 0


def test_the_policy_list_refuses_invalid_rules() -> None:
    with pytest.raises(ValueError, match="unknown action"):
        PolicyRule(rule_id="r", subject="s", team="quant", actions=("delete",), resource="t")
    with pytest.raises(ValueError, match="repeat"):
        PolicyRule(rule_id="r", subject="s", team="quant", actions=("read", "read"), resource="t")
    with pytest.raises(ValueError, match="unknown condition"):
        PolicyRule(
            rule_id="r",
            subject="s",
            team="quant",
            actions=("read",),
            resource="t",
            conditions={"colour": "red"},
        )
    with pytest.raises(TypeError):
        PolicyRule(rule_id="r", subject="s", team="quant", actions="read", resource="t")
    with pytest.raises(ValueError, match="unique"):
        PolicyList(
            version="v1",
            rules=(
                PolicyRule(rule_id="r", subject="s", team="quant", actions=("read",), resource="a"),
                PolicyRule(rule_id="r", subject="s", team="quant", actions=("read",), resource="b"),
            ),
        )
    assert set(ACTIONS) >= {"discover", "read", "write", "export"}
    rule = _policy().rules[0]
    with pytest.raises(TypeError):
        rule.conditions["purpose"] = "trading"  # type: ignore[index]
    with pytest.raises(ValueError, match="expires_at"):
        PolicyRule(
            rule_id="r",
            subject="s",
            team="quant",
            actions=("read",),
            resource="t",
            conditions={"expires_at": "next week"},
        )


def test_every_native_owner_gets_the_same_team_scoped_grants_as_the_policy_list() -> None:
    grants = compile_grants(_policy())
    for owner in NATIVE_OWNERS:
        owner_grants = grants.for_owner(owner)
        assert {g.rule_id: g.team for g in owner_grants} == {
            "researcher-reads-curated": "quant",
            "writer-loads-curated": "platform",
        }
    assert grants.to_payload()["owners"]["gateway"][0]["team"] == "quant"


def test_a_rule_requires_a_team_and_grants_carry_it() -> None:
    with pytest.raises(TypeError):
        PolicyRule(rule_id="r", subject="s", actions=("read",), resource="t")  # type: ignore[call-arg]
    with pytest.raises(ValueError, match="team"):
        PolicyRule(rule_id="r", subject="s", team="  ", actions=("read",), resource="t")
    rule = PolicyRule(rule_id="r", subject="s", team="quant", actions=("read",), resource="t")
    assert rule.to_payload()["team"] == "quant"
    grant = compile_grants(PolicyList(version="v1", rules=(rule,))).for_owner("gateway")[0]
    assert grant.team == "quant"
    assert grant.to_payload()["team"] == "quant"
