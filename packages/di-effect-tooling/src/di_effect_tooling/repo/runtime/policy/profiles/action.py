"""Action-profile runtime loading.

Responsibility: load action-owned profiles from the tracked action-profile contract table.
Usage: call ``load_action_profile`` with one canonical ``act:*`` identifier.
Boundary: resolves profile coordinates only from the action-profile contract SSOT.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

import di_effect_tooling.repo.policy.contracts.action_profiles as action_profile_contracts
from di_effect_tooling.repo.runtime.policy.loading import load_toml_pkgdata_profile_strict

# ============================================================================
# Public API
# ============================================================================


def action_profile_contract(action_id: str) -> action_profile_contracts.ActionProfileContract:
    """Return the tracked action-profile contract row for one action id."""
    token = str(action_id or '').strip()
    rows = cast(
        Tuple[action_profile_contracts.ActionProfileContract, ...],
        action_profile_contracts.ACTION_PROFILE_CONTRACT_ROWS,
    )
    for row in rows:
        if row.action_id == token:
            return row
    message = f'Unknown action profile id: {token or "<blank>"}'
    raise ValueError(message)


def action_profile_env_key(action_id: str) -> str:
    """Return the override env key declared by one action-profile contract."""
    return action_profile_contract(action_id).env_key


def action_profile_env_key_for_surface(surface: str) -> str:
    """Return the override env key declared for one command surface."""
    token = str(surface or '').strip()
    rows = cast(
        Tuple[action_profile_contracts.ActionProfileContract, ...],
        action_profile_contracts.ACTION_PROFILE_CONTRACT_ROWS,
    )
    for row in rows:
        if row.surface == token:
            return row.env_key
    message = f'Unknown action profile surface: {token or "<blank>"}'
    raise ValueError(message)


def load_action_profile(
    action_id: str,
    *,
    open_list_paths: Tuple[Tuple[str, ...], ...] = (),
    normalize_override_payload: Optional[
        Callable[[Dict[object, object]], Dict[object, object]]
    ] = None,
) -> Dict[str, object]:
    """Load one action profile through the canonical action-profile contract row."""
    row = action_profile_contract(action_id)
    payload = load_toml_pkgdata_profile_strict(
        package=str(action_profile_contracts.ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE),
        pkgdata_rel=row.pkgdata_rel,
        default_rel=Path(row.repo_profile),
        env_key=row.env_key,
        open_list_paths=open_list_paths,
        normalize_override_payload=normalize_override_payload,
    )
    return {str(key): value for key, value in payload.items()}


def action_profile_defaults(action_id: str) -> Dict[str, object]:
    """Load the required defaults table for one action profile."""
    return action_profile_table(
        load_action_profile(action_id),
        'defaults',
        action_id=action_id,
    )


def action_profile_table(
    profile: Mapping[str, object],
    table_name: str,
    *,
    action_id: str,
) -> Dict[str, object]:
    """Return one required action-profile table as a string-keyed mapping."""
    table = profile.get(table_name)
    if not isinstance(table, MappingABC):
        raise TypeError(f'Action profile {action_id} must define mapping {table_name}.')
    return {str(key): value for key, value in table.items()}
