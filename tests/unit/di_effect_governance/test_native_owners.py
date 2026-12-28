"""Tests for the native owner team declarations projected from the policy list."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.native_owners import KUBERNETES_TEAM_ANNOTATION
from di_effect_governance.policy.native_owners import dolphindb_group_grants
from di_effect_governance.policy.native_owners import kubernetes_namespaces
from di_effect_governance.policy.native_owners import openmetadata_teams
from di_effect_governance.policy.native_owners import team_slug


def _rule(
    rule_id: str,
    team: str,
    actions: tuple[str, ...],
    resource: str = "curated.bars",
) -> PolicyRule:
    return PolicyRule(
        rule_id=rule_id,
        subject="agent:research",
        team=team,
        actions=actions,
        resource=resource,
    )


def _policy(*rules: PolicyRule) -> PolicyList:
    return PolicyList(version="2026-12-28.1", rules=rules)


def test_each_team_projects_to_a_kubernetes_namespace_openmetadata_team_and_dolphindb_group() -> (
    None
):
    policy = _policy(
        _rule("quant-reads", "Quant Team", ("read",)),
        _rule("platform-reads", "platform", ("read",)),
    )
    assert kubernetes_namespaces(policy) == (
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {
                "name": "di-team-quant-team",
                "annotations": {KUBERNETES_TEAM_ANNOTATION: "Quant Team"},
            },
        },
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {
                "name": "di-team-platform",
                "annotations": {KUBERNETES_TEAM_ANNOTATION: "platform"},
            },
        },
    )
    teams = openmetadata_teams(policy)
    assert [team["name"] for team in teams] == ["di-team-quant-team", "di-team-platform"]
    assert teams[0] == {
        "name": "di-team-quant-team",
        "displayName": "Quant Team",
        "teamType": "Group",
    }
    groups = dolphindb_group_grants(policy)
    assert [group.name for group in groups] == ["di-team-quant-team", "di-team-platform"]
    assert groups[0].team == "Quant Team"
    assert team_slug("Quant Team") == "quant-team"


def test_dolphindb_groups_map_measured_privileges_and_list_unmapped_actions() -> None:
    policy = _policy(
        _rule("quant-reads", "quant", ("discover", "read", "export"), "curated.bars"),
        _rule("quant-writes", "quant", ("write",), "dfs://quant/pt"),
    )
    (group,) = dolphindb_group_grants(policy)
    assert group.name == "di-team-quant"
    assert [(grant.privilege, grant.resource, grant.rule_id) for grant in group.privileges] == [
        ("TABLE_READ", "curated.bars", "quant-reads"),
        ("TABLE_WRITE", "dfs://quant/pt", "quant-writes"),
    ]
    assert all(grant.group == "di-team-quant" for grant in group.privileges)
    assert group.unmapped == (("quant-reads", "discover"), ("quant-reads", "export"))


def test_a_team_yielding_an_invalid_slug_is_refused_and_a_collision_stays_visible() -> None:
    assert team_slug("a" * 22) == "a" * 22
    with pytest.raises(ValueError, match="slug"):
        team_slug("")
    for team in ("---", "中文", "a" * 23):
        with pytest.raises(ValueError, match="slug"):
            team_slug(team)
        bad = _policy(_rule("x", team, ("read",)))
        for projection in (kubernetes_namespaces, openmetadata_teams, dolphindb_group_grants):
            with pytest.raises(ValueError, match="slug"):
                projection(bad)
    policy = _policy(
        _rule("alpha", "Quant-One", ("read",)),
        _rule("beta", "quant_one", ("read",)),
    )
    assert kubernetes_namespaces(policy) == (
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {
                "name": "di-team-quant-one",
                "annotations": {KUBERNETES_TEAM_ANNOTATION: "Quant-One"},
            },
        },
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {
                "name": "di-team-quant-one",
                "annotations": {KUBERNETES_TEAM_ANNOTATION: "quant_one"},
            },
        },
    )


def test_a_policy_list_without_rules_yields_no_declarations() -> None:
    policy = _policy()
    assert kubernetes_namespaces(policy) == ()
    assert openmetadata_teams(policy) == ()
    assert dolphindb_group_grants(policy) == ()
