"""Apply the projected OpenMetadata team declarations through the OpenMetadata REST API.

Responsibility: PUT each projected team payload to the server's team endpoint and report the
created teams and the existing ones.
Usage: pass a client from openmetadata_client(host, token) and the output of openmetadata_teams.
Boundary: no team hierarchy, roles, policies or memberships; no connection or token handling.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Sequence
from typing import TYPE_CHECKING

from attrs import frozen

from di_effect_governance.catalog.openmetadata import openmetadata_answer
from di_effect_governance.policy.native_owners import NATIVE_NAME_PREFIX
from di_effect_governance.policy.native_owners import SLUG_MAX_LENGTH

if TYPE_CHECKING:
    import httpx

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = (
    "OpenMetadataProvisioning",
    "apply_openmetadata_teams",
)

_CREATED = 201
_EXISTING = 200
_MAX_NAME = len(NATIVE_NAME_PREFIX) + SLUG_MAX_LENGTH
_SAFE_NAME = re.compile(rf"{re.escape(NATIVE_NAME_PREFIX)}[a-z0-9]+(?:-[a-z0-9]+)*")
_TEAM_TYPE = "Group"


# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenMetadataProvisioning:
    """What one application of the team payloads created and found."""

    created: tuple[str, ...]
    existing: tuple[str, ...]


def apply_openmetadata_teams(
    client: httpx.Client, teams: Sequence[Mapping[str, object]]
) -> OpenMetadataProvisioning:
    """PUT each team payload to `/v1/teams`; 201 is created, 200 is existing."""
    payloads = tuple(_validated(team) for team in teams)
    created: list[str] = []
    existing: list[str] = []
    for payload in payloads:
        response = client.put("/v1/teams", json=payload)
        openmetadata_answer(response)
        name = str(payload["name"])
        if response.status_code == _CREATED:
            created.append(name)
        elif response.status_code == _EXISTING:
            existing.append(name)
        else:
            message = f"OpenMetadata answered {response.status_code} to PUT /v1/teams for {name!r}"
            raise RuntimeError(message)
    return OpenMetadataProvisioning(created=tuple(created), existing=tuple(existing))


# ============================================================================
# Private Helpers
# ============================================================================


def _validated(team: Mapping[str, object]) -> dict[str, str]:
    """Return the canonical payload, or refuse one outside the projected form."""
    name = team.get("name")
    display_name = team.get("displayName")
    team_type = team.get("teamType")
    if not isinstance(name, str) or len(name) > _MAX_NAME or not _SAFE_NAME.fullmatch(name):
        raise ValueError(f"unsafe OpenMetadata team name {name!r}")
    if not isinstance(display_name, str) or not display_name.strip():
        raise ValueError(f"team {name!r} has no display name")
    if team_type != _TEAM_TYPE:
        raise ValueError(f"team {name!r} has teamType {team_type!r}, not {_TEAM_TYPE!r}")
    return {"name": name, "displayName": display_name, "teamType": _TEAM_TYPE}
