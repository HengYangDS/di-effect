"""Tests for applying the projected DolphinDB team declarations through a script runner."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.dolphindb_provisioning import DolphinDBProvisioning
from di_effect_governance.policy.dolphindb_provisioning import apply_dolphindb_groups
from di_effect_governance.policy.native_owners import DolphinDBGroup
from di_effect_governance.policy.native_owners import DolphinDBPrivilegeGrant
from di_effect_governance.policy.native_owners import dolphindb_group_grants

# ============================================================================
# Private Helpers
# ============================================================================


class _Server:
    """A DolphinDB stand-in with the measured group and grant behaviour."""

    def __init__(self, groups: tuple[str, ...] = ()) -> None:
        self.groups = list(groups)
        self.grants: list[tuple[str, str, str]] = []
        self.scripts: list[str] = []

    def run(self, script: str) -> object:
        self.scripts.append(script)
        if script == "getGroupList()":
            return list(self.groups)
        if script.startswith("createGroup("):
            name = script[len('createGroup("') : -2]
            if name in self.groups:
                raise RuntimeError(f"The group [{name}] has been existed.")
            self.groups.append(name)
            return None
        if script.startswith("grant("):
            granted = script[len('grant("') : -1].split('", ')
            group, rest = granted[0], granted[1]
            privilege, resource = rest.split(", ")
            self.grants.append((group, privilege, resource.strip('"')))
            return None
        raise AssertionError(f"unexpected script {script!r}")


def _policy(*rules: PolicyRule) -> PolicyList:
    return PolicyList(version="2026-12-30.1", rules=rules)


def _rule(rule_id: str, team: str, actions: tuple[str, ...]) -> PolicyRule:
    return PolicyRule(
        rule_id=rule_id,
        subject="agent:research",
        team=team,
        actions=actions,
        resource="dfs://prov/pt",
    )


# ============================================================================
# Tests
# ============================================================================


def test_missing_groups_are_created_and_every_grant_is_reissued_idempotently() -> None:
    policy = _policy(
        _rule("quant-reads", "Quant Team", ("read",)),
        _rule("risk-writes", "risk", ("read", "write", "export")),
    )
    groups = dolphindb_group_grants(policy)
    server = _Server(groups=("di-team-quant-team",))

    first = apply_dolphindb_groups(server, groups)

    assert first == DolphinDBProvisioning(
        created=("di-team-risk",),
        existing=("di-team-quant-team",),
        granted=(
            DolphinDBPrivilegeGrant(
                "di-team-quant-team", "quant-reads", "TABLE_READ", "dfs://prov/pt"
            ),
            DolphinDBPrivilegeGrant("di-team-risk", "risk-writes", "TABLE_READ", "dfs://prov/pt"),
            DolphinDBPrivilegeGrant("di-team-risk", "risk-writes", "TABLE_WRITE", "dfs://prov/pt"),
        ),
        unmapped=(("risk-writes", "export"),),
    )
    assert server.groups == ["di-team-quant-team", "di-team-risk"]

    server.scripts.clear()
    second = apply_dolphindb_groups(server, groups)

    assert second.created == ()
    assert second.existing == ("di-team-quant-team", "di-team-risk")
    assert server.scripts == [
        "getGroupList()",
        'grant("di-team-quant-team", TABLE_READ, "dfs://prov/pt")',
        'grant("di-team-risk", TABLE_READ, "dfs://prov/pt")',
        'grant("di-team-risk", TABLE_WRITE, "dfs://prov/pt")',
    ]
    assert server.grants == [(g.group, g.privilege, g.resource) for g in first.granted] * 2


def test_an_unsafe_literal_is_refused_before_any_script_runs() -> None:
    unsafe = (
        DolphinDBGroup(name='di-team-a"); dropGroup("x', team="a", privileges=(), unmapped=()),
        DolphinDBGroup(
            name="di-team-a",
            team="a",
            privileges=(
                DolphinDBPrivilegeGrant("di-team-a", "r", "TABLE_READ", "dfs://prov/my table"),
            ),
            unmapped=(),
        ),
        DolphinDBGroup(
            name="di-team-a",
            team="a",
            privileges=(DolphinDBPrivilegeGrant("di-team-a", "r", "TABLE_DENY", "dfs://prov/pt"),),
            unmapped=(),
        ),
    )
    for group in unsafe:
        server = _Server()
        with pytest.raises(ValueError):
            apply_dolphindb_groups(server, (group,))
        assert server.scripts == []
    safe = DolphinDBGroup(name="di-team-safe", team="safe", privileges=(), unmapped=())
    server = _Server()
    with pytest.raises(ValueError):
        apply_dolphindb_groups(server, (safe, unsafe[1]))
    assert server.scripts == []
