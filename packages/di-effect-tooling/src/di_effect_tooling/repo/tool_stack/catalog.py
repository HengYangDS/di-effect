"""Tool stack catalog policy helpers.

Responsibility: Load the canonical tool stack posture catalog from policy TOML.
Usage: Import constants in repo checks and discovery surfaces.
Boundary: Parse tracked policy only; no repository scanning here.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_scalar import require_bool
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

TOOL_STACK_REGISTRY_POLICY_ENV = 'DI_EFFECT_TOOL_STACK_REGISTRY_POLICY_PATH'
TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/tool_stack_registry.toml')
TOOL_STACK_REGISTRY_POLICY_PATH = TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH.as_posix()
TOOL_STACK_POLICY_ALLOWED_LAUNCHERS = (
    'compose',
    'command',
    'readme-only',
)
TOOL_STACK_POLICY_ALLOWED_TIERS = ('primary', 'extended', 'exploratory')
TOOL_STACK_POLICY_ALLOWED_PROOF_LANES = ('default', 'scheduled', 'manual')
TOOL_STACK_REGISTRY: Tuple['ToolStackRegistryEntry', ...]

# ============================================================================
# Public API
# ============================================================================


@frozen
class ToolStackLauncherProfile:
    """Tracked launcher profile for one tool stack."""

    variant: str
    target: str
    actions: Tuple[str, ...]
    default_args: Tuple[str, ...]
    example_actions: Tuple[str, ...]
    passthrough_actions: bool


@frozen
class ToolStackRegistryEntry:
    """Tracked posture for one tool stack."""

    name: str
    area: str
    tier: str
    proof_lane: str
    default_enabled: bool
    readme: str
    compose: Tuple[str, ...]
    launcher: str
    launcher_profiles: Tuple[ToolStackLauncherProfile, ...]


def validate_tool_stack_registry(
    entries: Tuple[ToolStackRegistryEntry, ...],
) -> Tuple[str, ...]:
    """Return semantic posture issues for registry entries."""
    issues = []
    compose_owners = {}
    for entry in entries:
        issues.extend(_validate_tool_stack_entry(entry))
        for compose_path in entry.compose:
            owner = compose_owners.setdefault(compose_path, entry.name)
            if owner != entry.name:
                issues.append(
                    f'stack `{entry.name}` reuses compose path `{compose_path}` already declared by `{owner}`'
                )
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _optional_string(
    raw: object,
    *,
    field: str,
    normalize_path: bool = False,
) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    return normalize_rel_path(raw) if normalize_path else raw.strip()


def _as_launcher_profiles(
    raw: object,
    *,
    launcher: str,
    field: str,
) -> Tuple[ToolStackLauncherProfile, ...]:
    """Return normalized launcher profiles for one registry entry."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list[dict], got {type(raw).__name__}')
    profiles: List[ToolStackLauncherProfile] = []
    for index, item in enumerate(raw):
        profile_field = f'{field}[{index}]'
        payload = _as_string_keyed_dict(item, field=profile_field)
        target = require_string(
            payload.get('target', ''),
            field=f'{profile_field}.target',
        )
        if launcher == 'command' and target.split()[:1] != [COMMAND_PLANE_PUBLIC_ENTRYPOINT]:
            message = f'{profile_field}.target must start with `{COMMAND_PLANE_PUBLIC_ENTRYPOINT}` for command launchers'
            raise ValueError(message)
        variant = _optional_string(
            payload.get('variant', ''),
            field=f'{profile_field}.variant',
        )
        actions = require_string_tuple(
            payload.get('actions', []),
            field=f'{profile_field}.actions',
        )
        default_args = require_string_tuple(
            payload.get('default_args', []),
            field=f'{profile_field}.default_args',
        )
        example_actions = require_string_tuple(
            payload.get('example_actions', []),
            field=f'{profile_field}.example_actions',
        )
        passthrough_actions = require_bool(
            payload.get('passthrough_actions', False),
            field=f'{profile_field}.passthrough_actions',
        )
        profiles.append(
            ToolStackLauncherProfile(
                variant=variant,
                target=target,
                actions=actions,
                default_args=default_args,
                example_actions=example_actions,
                passthrough_actions=passthrough_actions,
            )
        )
    return tuple(profiles)


def _validate_tool_stack_entry(entry: ToolStackRegistryEntry) -> Tuple[str, ...]:
    issues = []
    if not entry.readme:
        issues.append(f'stack `{entry.name}` must declare a readme path')
    issues.extend(_validate_tool_stack_launcher(entry))
    issues.extend(_validate_tool_stack_posture(entry))
    return tuple(issues)


def _validate_tool_stack_launcher(entry: ToolStackRegistryEntry) -> Tuple[str, ...]:
    if entry.launcher not in TOOL_STACK_POLICY_ALLOWED_LAUNCHERS:
        allowed = ', '.join(TOOL_STACK_POLICY_ALLOWED_LAUNCHERS)
        return (f'stack `{entry.name}` launcher must be one of: {allowed}',)
    issues = []
    if entry.launcher == 'compose' and not entry.compose:
        issues.append(f'compose launcher stack `{entry.name}` must declare compose files')
    if entry.launcher == 'compose' and entry.launcher_profiles:
        issues.append(f'compose launcher stack `{entry.name}` must not declare launcher profiles')
    if entry.launcher == 'command' and not entry.launcher_profiles:
        issues.append(f'command launcher stack `{entry.name}` must declare launcher profiles')
    if (
        entry.launcher == 'command'
        and entry.compose
        and len(entry.compose) != len(entry.launcher_profiles)
    ):
        issues.append(
            f'command launcher stack `{entry.name}` must align compose variants with launcher profiles'
        )
    if entry.launcher == 'readme-only' and entry.compose:
        issues.append(f'readme-only stack `{entry.name}` must not declare compose files')
    if entry.launcher == 'readme-only' and entry.launcher_profiles:
        issues.append(f'readme-only stack `{entry.name}` must not declare launcher profiles')
    issues.extend(_validate_launcher_profiles(entry))
    return tuple(issues)


def _validate_launcher_profiles(entry: ToolStackRegistryEntry) -> Tuple[str, ...]:
    profiles = entry.launcher_profiles
    if not profiles:
        return ()
    issues = []
    seen_targets = set()
    seen_variants = set()
    multiple_profiles = len(profiles) > 1
    for profile in profiles:
        issues.extend(
            _validate_launcher_profile(
                entry,
                profile,
                multiple_profiles=multiple_profiles,
                seen_targets=seen_targets,
                seen_variants=seen_variants,
            )
        )
    return tuple(issues)


def _validate_launcher_profile(
    entry: ToolStackRegistryEntry,
    profile: ToolStackLauncherProfile,
    *,
    multiple_profiles: bool,
    seen_targets: set,
    seen_variants: set,
) -> Tuple[str, ...]:
    issues = []
    issues.extend(
        _validate_launcher_profile_identity(
            entry,
            profile,
            multiple_profiles=multiple_profiles,
            seen_targets=seen_targets,
            seen_variants=seen_variants,
        )
    )
    issues.extend(_validate_launcher_profile_actions(entry, profile))
    return tuple(issues)


def _validate_launcher_profile_identity(
    entry: ToolStackRegistryEntry,
    profile: ToolStackLauncherProfile,
    *,
    multiple_profiles: bool,
    seen_targets: set,
    seen_variants: set,
) -> Tuple[str, ...]:
    issues = []
    target_key = profile.target
    if target_key in seen_targets:
        issues.append(
            f'stack `{entry.name}` launcher profile target `{profile.target}` must be unique'
        )
    seen_targets.add(target_key)
    variant_key = profile.variant.strip().lower()
    if multiple_profiles and not profile.variant:
        issues.append(
            f'stack `{entry.name}` launcher profiles must declare variants when multiple profiles exist'
        )
    if profile.variant and variant_key in seen_variants:
        issues.append(
            f'stack `{entry.name}` launcher profile variant `{profile.variant}` must be unique'
        )
    if profile.variant:
        seen_variants.add(variant_key)
    return tuple(issues)


def _validate_launcher_profile_actions(
    entry: ToolStackRegistryEntry,
    profile: ToolStackLauncherProfile,
) -> Tuple[str, ...]:
    issues = []
    if profile.passthrough_actions and profile.actions:
        issues.append(
            f'stack `{entry.name}` launcher profile `{profile.target}` must not mix passthrough_actions with actions'
        )
    if not profile.passthrough_actions and not profile.actions:
        issues.append(
            f'stack `{entry.name}` launcher profile `{profile.target}` must declare actions'
        )
    return tuple(issues)


def _validate_tool_stack_posture(entry: ToolStackRegistryEntry) -> Tuple[str, ...]:
    issues = []
    if entry.tier == 'primary' and not entry.default_enabled:
        issues.append(f'primary stack `{entry.name}` must be default_enabled')
    if entry.tier == 'primary' and entry.proof_lane == 'manual':
        issues.append(f'primary stack `{entry.name}` must not use proof_lane `manual`')
    if entry.tier == 'exploratory' and entry.default_enabled:
        issues.append(f'exploratory stack `{entry.name}` must not be default_enabled')
    if entry.tier == 'exploratory' and entry.proof_lane != 'manual':
        issues.append(f'exploratory stack `{entry.name}` must use proof_lane `manual`')
    if entry.proof_lane == 'default' and not entry.default_enabled:
        issues.append(f'default proof stack `{entry.name}` must be default_enabled')
    return tuple(issues)


def _as_entries(raw: object) -> Tuple[ToolStackRegistryEntry, ...]:
    """Return normalized registry entries."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected stack list, got {type(raw).__name__}')
    entries: List[ToolStackRegistryEntry] = []
    seen_names: Set[str] = set()
    for item in raw:
        payload = _as_string_keyed_dict(item, field='stack item')
        name = require_string(payload.get('name', ''), field='stack.name')
        if name in seen_names:
            raise ValueError(f'Duplicate tool stack `{name}`')
        seen_names.add(name)
        area = require_string(payload.get('area', ''), field=f'stack[{name}].area')
        tier = require_string(payload.get('tier', ''), field=f'stack[{name}].tier')
        if tier not in TOOL_STACK_POLICY_ALLOWED_TIERS:
            allowed = ', '.join(TOOL_STACK_POLICY_ALLOWED_TIERS)
            raise ValueError(f'stack `{name}` tier must be one of: {allowed}')
        proof_lane = require_string(
            payload.get('proof_lane', ''),
            field=f'stack[{name}].proof_lane',
        )
        if proof_lane not in TOOL_STACK_POLICY_ALLOWED_PROOF_LANES:
            allowed = ', '.join(TOOL_STACK_POLICY_ALLOWED_PROOF_LANES)
            raise ValueError(f'stack `{name}` proof_lane must be one of: {allowed}')
        default_enabled = payload.get('default_enabled')
        if not isinstance(default_enabled, bool):
            raise TypeError(
                f'stack `{name}` default_enabled must be bool, got {type(default_enabled).__name__}'
            )
        readme = _optional_string(
            payload.get('readme', ''),
            field=f'stack[{name}].readme',
            normalize_path=True,
        )
        compose = require_string_tuple(
            payload.get('compose', []),
            field=f'stack[{name}].compose',
            normalize_paths=True,
        )
        launcher = require_string(payload.get('launcher', ''), field=f'stack[{name}].launcher')
        if launcher not in TOOL_STACK_POLICY_ALLOWED_LAUNCHERS:
            allowed = ', '.join(TOOL_STACK_POLICY_ALLOWED_LAUNCHERS)
            raise ValueError(f'stack `{name}` launcher must be one of: {allowed}')
        launcher_profiles = _as_launcher_profiles(
            payload.get('launcher_profile', []),
            launcher=launcher,
            field=f'stack[{name}].launcher_profile',
        )
        entries.append(
            ToolStackRegistryEntry(
                name=name,
                area=area,
                tier=tier,
                proof_lane=proof_lane,
                default_enabled=default_enabled,
                readme=readme,
                compose=compose,
                launcher=launcher,
                launcher_profiles=launcher_profiles,
            )
        )
    return tuple(entries)


def _as_string_keyed_dict(raw: object, *, field: str) -> Dict[str, object]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected {field} dict, got {type(raw).__name__}')
    payload: Dict[str, object] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise TypeError(f'Expected {field} string keys, got {type(key).__name__}')
        payload[key] = value
    return payload


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=TOOL_STACK_REGISTRY_POLICY_ENV,
    default_rel=TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH,
)
TOOL_STACK_REGISTRY = _as_entries(_POLICY_PAYLOAD['stack'])
