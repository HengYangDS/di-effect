"""Action profile contract policy helpers.

Responsibility: Load RepoOS-native action profile contracts from policy TOML.
Usage: Import constants in action profile checks.
Boundary: Parse policy file with strict validation and RepoOS cross-checks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.repo_ontology.bindings import repo_contract_binding_indexes
from di_effect_tooling.repo.repo_ontology.bindings import resolve_asset_kind_prefix
from di_effect_tooling.repo.repo_ontology.bindings import validate_repo_contract_binding
from di_effect_tooling.repo.repo_ontology.identifiers import validate_prefixed_id
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

ACTION_PROFILE_CONTRACTS_POLICY_ENV = 'DI_EFFECT_ACTION_PROFILE_CONTRACTS_PATH'
ACTION_PROFILE_CONTRACTS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/action_profile_contracts.toml'
)
ACTION_PROFILE_CONTRACTS_POLICY_PATH = ACTION_PROFILE_CONTRACTS_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'ACTION_PROFILE_CONTRACTS_ACTION_ASSET_KIND',
    'ACTION_PROFILE_CONTRACTS_ACTION_SURFACE_ROLE',
    'ACTION_PROFILE_CONTRACTS_PROFILE_ASSET_KIND',
    'ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE',
    'ACTION_PROFILE_CONTRACT_ROWS',
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ActionProfileContract:
    """One canonical action profile contract row."""

    action_id: str
    surface: str
    env_key: str
    repo_profile: str
    pkgdata_rel: Tuple[str, ...]


if TYPE_CHECKING:
    ACTION_PROFILE_CONTRACTS_ACTION_ASSET_KIND: str
    ACTION_PROFILE_CONTRACTS_ACTION_SURFACE_ROLE: str
    ACTION_PROFILE_CONTRACTS_PROFILE_ASSET_KIND: str
    ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE: str
    ACTION_PROFILE_CONTRACT_ROWS: Tuple[ActionProfileContract, ...]

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_action_surface(value: str) -> str:
    surface = normalize_rel_path(value)
    kind, separator, ref = surface.partition(':')
    if separator != ':' or not ref:
        raise ValueError('action.surface must be prefixed with "command:"')
    if kind == 'command':
        if not ref.strip():
            raise ValueError('action.surface command refs must be non-empty')
        return f'command:{ref.strip()}'
    raise ValueError('action.surface must use the "command" scheme')


def _parse_action_rows(raw: object, *, action_prefix: str) -> Tuple[ActionProfileContract, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected action list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected action list[dict], got {type(item).__name__}')
        item_dict = cast(Dict[str, object], item)
        action_id = validate_prefixed_id(
            require_string(item_dict['action_id'], field='action.action_id'),
            prefix=action_prefix,
            field='action.action_id',
        )
        surface = _parse_action_surface(
            require_string(item_dict['surface'], field='action.surface')
        )
        env_key = require_string(item_dict['env_key'], field='action.env_key')
        repo_profile = normalize_rel_path(
            require_string(item_dict['repo_profile'], field='action.repo_profile')
        )
        pkgdata_rel = require_string_tuple(
            item_dict['pkgdata_rel'],
            field='action.pkgdata_rel',
        )
        if not pkgdata_rel:
            raise ValueError('action.pkgdata_rel must be non-empty')
        rows.append(
            ActionProfileContract(
                action_id=action_id,
                surface=surface,
                env_key=env_key,
                repo_profile=repo_profile,
                pkgdata_rel=pkgdata_rel,
            )
        )
    row_tuple = tuple(rows)
    _validate_unique_rows(row_tuple)
    return row_tuple


def _validate_unique_rows(rows: Tuple[ActionProfileContract, ...]) -> None:
    seen_ids = set()
    seen_surfaces = set()
    seen_env_keys = set()
    for row in rows:
        if row.action_id in seen_ids:
            raise ValueError(f'duplicate action_id {row.action_id!r}')
        if row.surface in seen_surfaces:
            raise ValueError(f'duplicate action.surface {row.surface!r}')
        if row.env_key in seen_env_keys:
            raise ValueError(f'duplicate action.env_key {row.env_key!r}')
        seen_ids.add(row.action_id)
        seen_surfaces.add(row.surface)
        seen_env_keys.add(row.env_key)


def _load_policy_payload() -> Dict[str, object]:
    return load_toml_policy_strict(
        env_key=ACTION_PROFILE_CONTRACTS_POLICY_ENV,
        default_rel=ACTION_PROFILE_CONTRACTS_POLICY_DEFAULT_PATH,
    )


def _build_policy_values(payload: Dict[str, object]) -> Dict[str, object]:
    values: Dict[str, object] = {}
    asset_kind_prefixes, role_asset_kinds = repo_contract_binding_indexes()

    contracts = cast(Dict[str, object], payload['contracts'])
    action_asset_kind = require_string(
        contracts['action_asset_kind'],
        field='contracts.action_asset_kind',
    )
    action_surface_role = require_string(
        contracts['action_surface_role'],
        field='contracts.action_surface_role',
    )
    profile_asset_kind = require_string(
        contracts['profile_asset_kind'],
        field='contracts.profile_asset_kind',
    )

    action_prefix = validate_repo_contract_binding(
        asset_kind=action_asset_kind,
        surface_role=action_surface_role,
        asset_kind_prefixes=asset_kind_prefixes,
        role_asset_kinds=role_asset_kinds,
        asset_field='contracts.action_asset_kind',
        role_field='contracts.action_surface_role',
    )
    resolve_asset_kind_prefix(
        profile_asset_kind,
        asset_kind_prefixes=asset_kind_prefixes,
        field='contracts.profile_asset_kind',
    )

    loader = cast(Dict[str, object], payload['loader'])
    loader_package = require_string(loader['package'], field='loader.package')

    rows = _parse_action_rows(payload['action'], action_prefix=action_prefix)

    values['ACTION_PROFILE_CONTRACTS_ACTION_ASSET_KIND'] = action_asset_kind
    values['ACTION_PROFILE_CONTRACTS_ACTION_SURFACE_ROLE'] = action_surface_role
    values['ACTION_PROFILE_CONTRACTS_PROFILE_ASSET_KIND'] = profile_asset_kind
    values['ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE'] = loader_package
    values['ACTION_PROFILE_CONTRACT_ROWS'] = rows
    return values


def _load_default_policy_values() -> Dict[str, object]:
    return _build_policy_values(_load_policy_payload())


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    values_loader=_load_default_policy_values,
)
