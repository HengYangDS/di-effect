"""Native owner team declarations projected from the policy list.

Responsibility: turn a policy list's teams into the native team declarations of the Kubernetes,
OpenMetadata and DolphinDB owners, each carrying the team's mapped grants.
Usage: import when a deployment provisions a policy list's teams in a native owner.
Boundary: pure projection only; no native API call and no runtime decision point.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from types import MappingProxyType

from attrs import frozen

from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule

# ============================================================================
# Types and Constants
# ============================================================================

NATIVE_NAME_PREFIX = "di-team-"
# The native name is the 8-character prefix and the slug; a DolphinDB group name holds at most
# 30 characters (measured on 3.00.6) and a Kubernetes Namespace name 63.
SLUG_MAX_LENGTH = 22
KUBERNETES_TEAM_ANNOTATION = "di-effect/team"
DOLPHINDB_PRIVILEGES: Mapping[str, str] = MappingProxyType(
    {
        "read": "TABLE_READ",
        "write": "TABLE_WRITE",
    }
)

__all__ = (
    "DOLPHINDB_PRIVILEGES",
    "KUBERNETES_TEAM_ANNOTATION",
    "NATIVE_NAME_PREFIX",
    "SLUG_MAX_LENGTH",
    "DolphinDBGroup",
    "DolphinDBPrivilegeGrant",
    "dolphindb_group_grants",
    "is_native_name",
    "kubernetes_namespaces",
    "openmetadata_teams",
    "team_slug",
)

_SLUG_SEPARATOR = re.compile(r"[^a-z0-9]+")
_NATIVE_NAME = re.compile(rf"{NATIVE_NAME_PREFIX}[a-z0-9]+(?:-[a-z0-9]+)*")


# ============================================================================
# Public API
# ============================================================================


@frozen
class DolphinDBPrivilegeGrant:
    """One DolphinDB privilege grant: a group holds a privilege on a rule's resource."""

    group: str
    rule_id: str
    privilege: str
    resource: str


@frozen
class DolphinDBGroup:
    """One DolphinDB group of a team: its mapped privilege grants and unmapped rule actions."""

    name: str
    team: str
    privileges: tuple[DolphinDBPrivilegeGrant, ...]
    unmapped: tuple[tuple[str, str], ...]


def team_slug(team: str) -> str:
    """Return the team's native name stem; refuse an empty or over-long slug."""
    if not isinstance(team, str):
        raise TypeError("team must be a string")
    slug = _SLUG_SEPARATOR.sub("-", team.lower()).strip("-")
    if not slug:
        raise ValueError(f"team {team!r} yields an empty slug")
    if len(slug) > SLUG_MAX_LENGTH:
        raise ValueError(f"team {team!r} yields a slug longer than {SLUG_MAX_LENGTH} characters")
    return slug


def is_native_name(name: object) -> bool:
    """Return whether `name` is a team's native name: the prefix and a slug within the limit."""
    return (
        isinstance(name, str)
        and len(name) <= len(NATIVE_NAME_PREFIX) + SLUG_MAX_LENGTH
        and _NATIVE_NAME.fullmatch(name) is not None
    )


def kubernetes_namespaces(policy: PolicyList) -> tuple[dict[str, object], ...]:
    """Return one Kubernetes Namespace manifest per team, in sorted team order."""
    return tuple(
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {
                "name": _native_name(team),
                "annotations": {KUBERNETES_TEAM_ANNOTATION: team},
            },
        }
        for team in _teams(policy)
    )


def openmetadata_teams(policy: PolicyList) -> tuple[dict[str, object], ...]:
    """Return one OpenMetadata create-team payload per team, in sorted team order."""
    return tuple(
        {
            "name": _native_name(team),
            "displayName": team,
            "teamType": "Group",
        }
        for team in _teams(policy)
    )


def dolphindb_group_grants(policy: PolicyList) -> tuple[DolphinDBGroup, ...]:
    """Return one DolphinDB group per team with its mapped privileges and unmapped actions."""
    return tuple(
        _dolphindb_group(team, tuple(rule for rule in policy.rules if rule.team == team))
        for team in _teams(policy)
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _teams(policy: PolicyList) -> tuple[str, ...]:
    """Return the policy list's teams in sorted order; refuse a shared native slug."""
    teams = tuple(sorted({rule.team for rule in policy.rules}))
    seen: dict[str, str] = {}
    for team in teams:
        slug = team_slug(team)
        if slug in seen:
            raise ValueError(f"teams {seen[slug]!r} and {team!r} share the native slug {slug!r}")
        seen[slug] = team
    return teams


def _native_name(team: str) -> str:
    """Return the native name of a team: the prefix and its slug."""
    return f"{NATIVE_NAME_PREFIX}{team_slug(team)}"


def _dolphindb_group(team: str, rules: tuple[PolicyRule, ...]) -> DolphinDBGroup:
    """Build one team's DolphinDB group from its rules."""
    name = _native_name(team)
    privileges: list[DolphinDBPrivilegeGrant] = []
    unmapped: list[tuple[str, str]] = []
    for rule in rules:
        for action in rule.actions:
            privilege = DOLPHINDB_PRIVILEGES.get(action)
            if privilege is None:
                unmapped.append((rule.rule_id, action))
                continue
            privileges.append(
                DolphinDBPrivilegeGrant(
                    group=name,
                    rule_id=rule.rule_id,
                    privilege=privilege,
                    resource=rule.resource,
                )
            )
    return DolphinDBGroup(
        name=name,
        team=team,
        privileges=tuple(privileges),
        unmapped=tuple(unmapped),
    )
