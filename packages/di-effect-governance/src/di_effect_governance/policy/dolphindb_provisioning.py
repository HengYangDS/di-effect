"""Apply the projected DolphinDB team declarations through the DolphinDB API.

Responsibility: create each missing DolphinDB team group and re-issue every mapped privilege
grant idempotently through a caller-supplied script runner.
Usage: pass a connected DolphinDB session and the output of dolphindb_group_grants.
Boundary: no DolphinDB client import or credential handling; the runner is trusted to be
connected as an administrator.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from collections.abc import Sequence
from typing import Protocol

from attrs import frozen

from di_effect_governance.policy.native_owners import DOLPHINDB_PRIVILEGES
from di_effect_governance.policy.native_owners import DolphinDBGroup
from di_effect_governance.policy.native_owners import DolphinDBPrivilegeGrant

# ============================================================================
# Types and Constants
# ============================================================================

DOLPHINDB_GRANT_PRIVILEGES = frozenset(DOLPHINDB_PRIVILEGES.values())

__all__ = (
    "DOLPHINDB_GRANT_PRIVILEGES",
    "DolphinDBProvisioning",
    "ScriptRunner",
    "apply_dolphindb_groups",
)

_SAFE_LITERAL = re.compile(r"[A-Za-z0-9_.:/\-]+")


# ============================================================================
# Public API
# ============================================================================


class ScriptRunner(Protocol):
    """A connected DolphinDB session that can run one script."""

    def run(self, script: str) -> object:
        """Run one DolphinDB script and return its value."""


@frozen
class DolphinDBProvisioning:
    """What one application of the declarations created, found and issued."""

    created: tuple[str, ...]
    existing: tuple[str, ...]
    granted: tuple[DolphinDBPrivilegeGrant, ...]
    unmapped: tuple[tuple[str, str], ...]


def apply_dolphindb_groups(
    session: ScriptRunner, groups: Sequence[DolphinDBGroup]
) -> DolphinDBProvisioning:
    """Create the missing groups, then re-issue every mapped privilege grant."""
    _validate(groups)
    raw = session.run("getGroupList()")
    if not isinstance(raw, Iterable) or isinstance(raw, (str, bytes)):
        raise TypeError("getGroupList() did not return a list of group names")
    present = {str(name) for name in raw}
    created: list[str] = []
    existing: list[str] = []
    for group in groups:
        if group.name in present:
            existing.append(group.name)
            continue
        session.run(f'createGroup("{group.name}")')
        present.add(group.name)
        created.append(group.name)
    granted: list[DolphinDBPrivilegeGrant] = []
    for group in groups:
        for grant in group.privileges:
            session.run(f'grant("{grant.group}", {grant.privilege}, "{grant.resource}")')
            granted.append(grant)
    return DolphinDBProvisioning(
        created=tuple(created),
        existing=tuple(existing),
        granted=tuple(granted),
        unmapped=tuple(item for group in groups for item in group.unmapped),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _validate(groups: Sequence[DolphinDBGroup]) -> None:
    """Refuse an unsafe literal before any script runs."""
    for group in groups:
        _check_literal("group name", group.name)
        for grant in group.privileges:
            _check_literal("group name", grant.group)
            _check_literal("resource", grant.resource)
            if grant.privilege not in DOLPHINDB_GRANT_PRIVILEGES:
                raise ValueError(f"unsupported DolphinDB privilege {grant.privilege!r}")


def _check_literal(kind: str, value: str) -> None:
    if not _SAFE_LITERAL.fullmatch(value):
        raise ValueError(f"DolphinDB {kind} {value!r} holds characters outside the safe set")
