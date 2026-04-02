"""Action profile contract policy helpers.

Responsibility: Load RepoOS-native action profile contracts from policy TOML.
Usage: Import constants in action profile checks.
Boundary: Parse policy file with strict validation and RepoOS cross-checks.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.repo_ontology.api import load_repo_ontology_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ACTION_PROFILE_CONTRACTS_ACTION_ASSET_KIND',
    'ACTION_PROFILE_CONTRACTS_ACTION_SURFACE_ROLE',
    'ACTION_PROFILE_CONTRACTS_FORBIDDEN_CONSTANT_PREFIXES',
    'ACTION_PROFILE_CONTRACTS_LOADER_FUNCTION',
    'ACTION_PROFILE_CONTRACTS_LOADER_MODULE',
    'ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE',
    'ACTION_PROFILE_CONTRACTS_POLICY_DEFAULT_PATH',
    'ACTION_PROFILE_CONTRACTS_POLICY_ENV',
    'ACTION_PROFILE_CONTRACTS_POLICY_PATH',
    'ACTION_PROFILE_CONTRACTS_PROFILE_ASSET_KIND',
    'ACTION_PROFILE_CONTRACT_ROWS',
    'ActionProfileContract',
]

# ============================================================================
# Types and Constants
# ============================================================================

ACTION_PROFILE_CONTRACTS_POLICY_ENV = 'DI_EFFECT_ACTION_PROFILE_CONTRACTS_PATH'
_ACTION_PROFILE_LEGACY_ENV = 'DI_EFFECT_LAYERED_DEFAULTS_POLICY_PATH'
ACTION_PROFILE_CONTRACTS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/action_profile_contracts.toml'
)
ACTION_PROFILE_CONTRACTS_POLICY_PATH = ACTION_PROFILE_CONTRACTS_POLICY_DEFAULT_PATH.as_posix()

ACTION_PROFILE_CONTRACTS_ACTION_ASSET_KIND: object
ACTION_PROFILE_CONTRACTS_ACTION_SURFACE_ROLE: object
ACTION_PROFILE_CONTRACTS_PROFILE_ASSET_KIND: object
ACTION_PROFILE_CONTRACTS_LOADER_MODULE: object
ACTION_PROFILE_CONTRACTS_LOADER_FUNCTION: object
ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE: object
ACTION_PROFILE_CONTRACTS_FORBIDDEN_CONSTANT_PREFIXES: object
ACTION_PROFILE_CONTRACT_ROWS: object


@frozen
class ActionProfileContract:
    """One canonical action profile contract row.

    Attributes:
        action_id (str): Stored action id.
        script (str): Stored script.
        env_key (str): Stored env key.
        repo_profile (str): Stored repo profile.
        pkgdata_rel (Tuple[str, ...]): Stored pkgdata rel.
    """

    action_id: str
    script: str
    env_key: str
    repo_profile: str
    pkgdata_rel: Tuple[str, ...]


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(raw: object, *, field: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    value = raw.strip()
    if not value:
        raise ValueError(f'{field} must be non-empty')
    return value


def _as_string_tuple(
    raw: object,
    *,
    field: str,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {field} list[str], got {type(item).__name__}')
        value = normalize_rel_path(item) if normalize_paths else item.strip()
        if value:
            values.append(value)
    return tuple(values)


def _repo_ontology_indexes() -> Tuple[Dict[str, str], Dict[str, Set[str]]]:
    ontology = load_repo_ontology_strict()
    asset_kind_prefixes = {}
    role_asset_kinds: Dict[str, Set[str]] = {}
    for asset_kind in ontology.asset_kinds:
        asset_kind_prefixes[asset_kind.name] = asset_kind.id_prefix
    for surface in ontology.surface_roles:
        role_asset_kinds.setdefault(surface.role, set()).add(surface.primary_asset_kind)
    return asset_kind_prefixes, role_asset_kinds


def _validate_repo_contract_binding(
    *,
    asset_kind: str,
    surface_role: str,
    asset_kind_prefixes: Dict[str, str],
    role_asset_kinds: Dict[str, Set[str]],
    asset_field: str,
    role_field: str,
) -> str:
    prefix = asset_kind_prefixes.get(asset_kind)
    if prefix is None:
        raise ValueError(f'{asset_field} uses unknown RepoOS asset kind {asset_kind!r}')
    supported_asset_kinds = role_asset_kinds.get(surface_role, set())
    if asset_kind not in supported_asset_kinds:
        raise ValueError(
            f'{role_field} must resolve to a RepoOS surface role for asset kind {asset_kind!r}'
        )
    return prefix


def _validate_prefixed_id(raw: str, *, prefix: str, field: str) -> str:
    value = _as_string(raw, field=field)
    expected_prefix = prefix + ':'
    if not value.startswith(expected_prefix):
        raise ValueError(f'{field} must start with {expected_prefix!r}')
    return value


def _parse_action_rows(raw: object, *, action_prefix: str) -> Tuple[ActionProfileContract, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected action list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected action list[dict], got {type(item).__name__}')
        item_dict = cast(Dict[str, object], item)
        action_id = _validate_prefixed_id(
            _as_string(item_dict['action_id'], field='action.action_id'),
            prefix=action_prefix,
            field='action.action_id',
        )
        script = normalize_rel_path(_as_string(item_dict['script'], field='action.script'))
        if not script.startswith('scripts/'):
            raise ValueError('action.script must stay under scripts/')
        env_key = _as_string(item_dict['env_key'], field='action.env_key')
        repo_profile = normalize_rel_path(
            _as_string(item_dict['repo_profile'], field='action.repo_profile')
        )
        pkgdata_rel = _as_string_tuple(
            item_dict['pkgdata_rel'],
            field='action.pkgdata_rel',
        )
        if not pkgdata_rel:
            raise ValueError('action.pkgdata_rel must be non-empty')
        rows.append(
            ActionProfileContract(
                action_id=action_id,
                script=script,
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
    seen_scripts = set()
    seen_env_keys = set()
    for row in rows:
        if row.action_id in seen_ids:
            raise ValueError(f'duplicate action_id {row.action_id!r}')
        if row.script in seen_scripts:
            raise ValueError(f'duplicate action.script {row.script!r}')
        if row.env_key in seen_env_keys:
            raise ValueError(f'duplicate action.env_key {row.env_key!r}')
        seen_ids.add(row.action_id)
        seen_scripts.add(row.script)
        seen_env_keys.add(row.env_key)


def _load_policy_payload() -> Dict[str, object]:
    env_key = ACTION_PROFILE_CONTRACTS_POLICY_ENV
    if (
        not os.environ.get(env_key, '').strip()
        and os.environ.get(_ACTION_PROFILE_LEGACY_ENV, '').strip()
    ):
        env_key = _ACTION_PROFILE_LEGACY_ENV
    return load_toml_policy_strict(
        env_key=env_key,
        default_rel=ACTION_PROFILE_CONTRACTS_POLICY_DEFAULT_PATH,
    )


def _apply_payload(payload: Dict[str, object]) -> None:
    global ACTION_PROFILE_CONTRACTS_ACTION_ASSET_KIND  # noqa: PLW0603
    global ACTION_PROFILE_CONTRACTS_ACTION_SURFACE_ROLE  # noqa: PLW0603
    global ACTION_PROFILE_CONTRACTS_PROFILE_ASSET_KIND  # noqa: PLW0603
    global ACTION_PROFILE_CONTRACTS_LOADER_MODULE  # noqa: PLW0603
    global ACTION_PROFILE_CONTRACTS_LOADER_FUNCTION  # noqa: PLW0603
    global ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE  # noqa: PLW0603
    global ACTION_PROFILE_CONTRACTS_FORBIDDEN_CONSTANT_PREFIXES  # noqa: PLW0603
    global ACTION_PROFILE_CONTRACT_ROWS  # noqa: PLW0603

    asset_kind_prefixes, role_asset_kinds = _repo_ontology_indexes()

    contracts = cast(Dict[str, object], payload['contracts'])
    action_asset_kind = _as_string(
        contracts['action_asset_kind'],
        field='contracts.action_asset_kind',
    )
    action_surface_role = _as_string(
        contracts['action_surface_role'],
        field='contracts.action_surface_role',
    )
    profile_asset_kind = _as_string(
        contracts['profile_asset_kind'],
        field='contracts.profile_asset_kind',
    )

    action_prefix = _validate_repo_contract_binding(
        asset_kind=action_asset_kind,
        surface_role=action_surface_role,
        asset_kind_prefixes=asset_kind_prefixes,
        role_asset_kinds=role_asset_kinds,
        asset_field='contracts.action_asset_kind',
        role_field='contracts.action_surface_role',
    )
    if profile_asset_kind not in asset_kind_prefixes:
        raise ValueError(
            f'contracts.profile_asset_kind uses unknown RepoOS asset kind {profile_asset_kind!r}'
        )

    loader = cast(Dict[str, object], payload['loader'])
    loader_module = _as_string(loader['module'], field='loader.module')
    loader_function = _as_string(loader['function'], field='loader.function')
    loader_package = _as_string(loader['package'], field='loader.package')

    forbidden = cast(Dict[str, object], payload['forbidden'])
    forbidden_prefixes = _as_string_tuple(
        forbidden['script_constant_prefixes'],
        field='forbidden.script_constant_prefixes',
    )
    rows = _parse_action_rows(payload['action'], action_prefix=action_prefix)

    ACTION_PROFILE_CONTRACTS_ACTION_ASSET_KIND = action_asset_kind
    ACTION_PROFILE_CONTRACTS_ACTION_SURFACE_ROLE = action_surface_role
    ACTION_PROFILE_CONTRACTS_PROFILE_ASSET_KIND = profile_asset_kind
    ACTION_PROFILE_CONTRACTS_LOADER_MODULE = loader_module
    ACTION_PROFILE_CONTRACTS_LOADER_FUNCTION = loader_function
    ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE = loader_package
    ACTION_PROFILE_CONTRACTS_FORBIDDEN_CONSTANT_PREFIXES = forbidden_prefixes
    ACTION_PROFILE_CONTRACT_ROWS = rows


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = _load_policy_payload()
if True:
    _apply_payload(_POLICY_PAYLOAD)
