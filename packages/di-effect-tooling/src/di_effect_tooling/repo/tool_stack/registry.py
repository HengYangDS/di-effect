"""Tool stack registry policy helpers.

Responsibility: Load the canonical tool stack posture registry from policy TOML.
Usage: Import constants in repo checks and discovery surfaces.
Boundary: Parse tracked policy only; no repository scanning here.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TOOL_STACK_POLICY_ALLOWED_LAUNCHERS',
    'TOOL_STACK_POLICY_ALLOWED_PROOF_LANES',
    'TOOL_STACK_POLICY_ALLOWED_TIERS',
    'TOOL_STACK_REGISTRY',
    'TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH',
    'TOOL_STACK_REGISTRY_POLICY_ENV',
    'TOOL_STACK_REGISTRY_POLICY_PATH',
    'ToolStackLauncherProfile',
    'ToolStackRegistryEntry',
    'validate_tool_stack_registry',
]

# ============================================================================
# Types and Constants
# ============================================================================

TOOL_STACK_REGISTRY_POLICY_ENV = 'DI_EFFECT_TOOL_STACK_REGISTRY_POLICY_PATH'
TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/tool_stack_registry.toml')
TOOL_STACK_REGISTRY_POLICY_PATH = TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH.as_posix()

TOOL_STACK_POLICY_ALLOWED_LAUNCHERS = (
    'compose',
    'runtime-manager',
    'module',
    'script',
    'readme-only',
)
TOOL_STACK_POLICY_ALLOWED_TIERS = ('primary', 'extended', 'exploratory')
TOOL_STACK_POLICY_ALLOWED_PROOF_LANES = ('default', 'scheduled', 'manual')

TOOL_STACK_REGISTRY = None  # type: object


@frozen
class ToolStackLauncherProfile:
    """Tracked launcher profile for one tool stack.

    Attributes:
        variant (str): Stored variant.
        target (str): Stored target.
        actions (Tuple[str, ...]): Stored actions.
        action_aliases (Tuple[Tuple[str, str], ...]): Stored action aliases.
        default_args (Tuple[str, ...]): Stored default args.
        example_actions (Tuple[str, ...]): Stored example actions.
        passthrough_actions (bool): Stored passthrough actions.
        forward_action (bool): Stored forward action.
    """

    variant: str
    target: str
    actions: Tuple[str, ...]
    action_aliases: Tuple[Tuple[str, str], ...]
    default_args: Tuple[str, ...]
    example_actions: Tuple[str, ...]
    passthrough_actions: bool
    forward_action: bool


@frozen
class ToolStackRegistryEntry:
    """Tracked posture for one tool stack.

    Attributes:
        name (str): Registry key for the tool stack.
        area (str): Governance area the tool stack belongs to.
        tier (str): Support tier for the tool stack.
        proof_lane (str): Proof lane used to validate the tool stack.
        default_enabled (bool): Whether the tool stack is enabled by default.
        readme (str): Relative path to the stack README, when declared.
        compose (Tuple[str, ...]): Relative compose files owned by the stack.
        launcher (str): Canonical launcher kind for the tool stack.
        launcher_profiles (Tuple[ToolStackLauncherProfile, ...]): Launcher-specific targets and action contracts.
    """

    name: str
    area: str
    tier: str
    proof_lane: str
    default_enabled: bool
    readme: str
    compose: Tuple[str, ...]
    launcher: str
    launcher_profiles: Tuple[ToolStackLauncherProfile, ...]


# ============================================================================
# Public API
# ============================================================================


def validate_tool_stack_registry(
    entries: Tuple[ToolStackRegistryEntry, ...],
) -> Tuple[str, ...]:
    """Return semantic posture issues for registry entries.

    Args:
        entries (Tuple[ToolStackRegistryEntry, ...]): Registry entries to validate.

    Returns:
        Tuple[str, ...]: Semantic posture issues discovered for the registry.
    """
    issues = []
    compose_owners = {}
    for entry in entries:
        issues.extend(_validate_tool_stack_entry(entry))
        for compose_path in entry.compose:
            owner = compose_owners.setdefault(compose_path, entry.name)
            if owner != entry.name:
                issues.append(
                    'stack `{0}` reuses compose path `{1}` already declared by `{2}`'.format(
                        entry.name,
                        compose_path,
                        owner,
                    )
                )
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(
    raw: object,
    *,
    field: str,
    allow_empty: bool = False,
    normalize_paths: bool = False,
) -> str:
    """Return normalized string payload.

    Args:
        raw (object): Candidate string payload.
        field (str): Field label used in validation errors.
        allow_empty (bool): Whether an empty normalized value is permitted.
        normalize_paths (bool): Whether to normalize the payload as a relative path.

    Returns:
        str: Normalized string payload.

    Raises:
        TypeError: Raised when ``raw`` is not a string.
        ValueError: Raised when the normalized value is empty but required.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    value = normalize_rel_path(raw) if normalize_paths else raw.strip()
    if not value and not allow_empty:
        raise ValueError(f'{field} requires a non-empty string')
    return value


def _as_string_tuple(
    raw: object,
    *,
    field: str,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Return normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        field (str): Field label used in validation errors.
        normalize_paths (bool): Whether to normalize each item as a relative path.

    Returns:
        Tuple[str, ...]: Normalized non-empty string values.

    Raises:
        TypeError: Raised when ``raw`` is not a list of strings.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list[str], got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {field} list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _as_bool(raw: object, *, field: str) -> bool:
    """Return validated bool payload.

    Args:
        raw (object): Input raw.
        field (str): Input field.

    Returns:
        bool: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if not isinstance(raw, bool):
        raise TypeError(f'Expected {field} bool, got {type(raw).__name__}')
    return raw


def _as_action_alias_pairs(
    raw: object,
    *,
    field: str,
) -> Tuple[Tuple[str, str], ...]:
    """Return normalized action-alias pairs.

    Args:
        raw (object): Input raw.
        field (str): Input field.

    Returns:
        Tuple[Tuple[str, str], ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list[str], got {type(raw).__name__}')
    values = []
    seen_keys = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {field} list[str], got {type(item).__name__}')
        token = item.strip()
        if not token:
            continue
        if '=' not in token:
            raise ValueError(f'{field} values must be `alias=action`: {token}')
        left, right = token.split('=', 1)
        alias = left.strip()
        action = right.strip()
        if not alias or not action:
            raise ValueError(f'{field} values must be `alias=action`: {token}')
        key = alias.lower()
        if key in seen_keys:
            raise ValueError(f'{field} duplicate alias: {alias}')
        seen_keys.add(key)
        values.append((alias, action))
    return tuple(values)


def _as_launcher_profiles(
    raw: object,
    *,
    launcher: str,
    field: str,
) -> Tuple[ToolStackLauncherProfile, ...]:
    """Return normalized launcher profiles for one registry entry.

    Args:
        raw (object): Candidate launcher-profile payload.
        launcher (str): Canonical launcher kind for the current entry.
        field (str): Field label used in validation errors.

    Returns:
        Tuple[ToolStackLauncherProfile, ...]: Normalized launcher profiles.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list[dict], got {type(raw).__name__}')
    normalize_target_paths = launcher == 'script'
    profiles = []
    for index, item in enumerate(raw):
        profile_field = '{0}[{1}]'.format(field, index)
        if not isinstance(item, dict):
            raise TypeError(f'Expected {field} list[dict], got {type(item).__name__}')
        profile_mapping = cast(Dict[str, object], item)
        target = _as_string(
            profile_mapping.get('target', ''),
            field='{0}.target'.format(profile_field),
            normalize_paths=normalize_target_paths,
        )
        variant = _as_string(
            profile_mapping.get('variant', ''),
            field='{0}.variant'.format(profile_field),
            allow_empty=True,
        )
        actions = _as_string_tuple(
            profile_mapping.get('actions', []),
            field='{0}.actions'.format(profile_field),
        )
        action_aliases = _as_action_alias_pairs(
            profile_mapping.get('action_aliases', []),
            field='{0}.action_aliases'.format(profile_field),
        )
        default_args = _as_string_tuple(
            profile_mapping.get('default_args', []),
            field='{0}.default_args'.format(profile_field),
        )
        example_actions = _as_string_tuple(
            profile_mapping.get('example_actions', []),
            field='{0}.example_actions'.format(profile_field),
        )
        passthrough_actions = _as_bool(
            profile_mapping.get('passthrough_actions', False),
            field='{0}.passthrough_actions'.format(profile_field),
        )
        forward_action = _as_bool(
            profile_mapping.get('forward_action', True),
            field='{0}.forward_action'.format(profile_field),
        )
        profiles.append(
            ToolStackLauncherProfile(
                variant=variant,
                target=target,
                actions=actions,
                action_aliases=action_aliases,
                default_args=default_args,
                example_actions=example_actions,
                passthrough_actions=passthrough_actions,
                forward_action=forward_action,
            )
        )
    return tuple(profiles)


def _validate_tool_stack_entry(entry: ToolStackRegistryEntry) -> Tuple[str, ...]:
    """Return semantic issues for one tool stack entry.

    Args:
        entry (ToolStackRegistryEntry): Input entry.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    issues = []
    if not entry.readme:
        issues.append(f'stack `{entry.name}` must declare a readme path')
    issues.extend(_validate_tool_stack_launcher(entry))
    issues.extend(_validate_tool_stack_posture(entry))
    return tuple(issues)


def _validate_tool_stack_launcher(entry: ToolStackRegistryEntry) -> Tuple[str, ...]:
    """Return launcher-specific issues for one tool stack entry.

    Args:
        entry (ToolStackRegistryEntry): Input entry.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    if entry.launcher not in TOOL_STACK_POLICY_ALLOWED_LAUNCHERS:
        allowed = ', '.join(TOOL_STACK_POLICY_ALLOWED_LAUNCHERS)
        return (f'stack `{entry.name}` launcher must be one of: {allowed}',)
    issues = []
    if entry.launcher == 'compose' and not entry.compose:
        issues.append(f'compose launcher stack `{entry.name}` must declare compose files')
    if entry.launcher == 'compose' and entry.launcher_profiles:
        issues.append(f'compose launcher stack `{entry.name}` must not declare launcher profiles')
    if entry.launcher in {'module', 'script'} and len(entry.launcher_profiles) != 1:
        issues.append(
            f'{entry.launcher} launcher stack `{entry.name}` must declare exactly one profile'
        )
    if entry.launcher == 'runtime-manager' and not entry.launcher_profiles:
        issues.append(f'runtime-manager stack `{entry.name}` must declare launcher profiles')
    if (
        entry.launcher == 'runtime-manager'
        and entry.compose
        and len(entry.compose) != len(entry.launcher_profiles)
    ):
        issues.append(
            f'runtime-manager stack `{entry.name}` must align compose variants with launcher profiles'
        )
    if entry.launcher == 'readme-only' and entry.compose:
        issues.append(f'readme-only stack `{entry.name}` must not declare compose files')
    if entry.launcher == 'readme-only' and entry.launcher_profiles:
        issues.append(f'readme-only stack `{entry.name}` must not declare launcher profiles')
    issues.extend(_validate_launcher_profiles(entry))
    return tuple(issues)


def _validate_launcher_profiles(entry: ToolStackRegistryEntry) -> Tuple[str, ...]:
    """Return launcher-profile issues for one tool stack entry.

    Args:
        entry (ToolStackRegistryEntry): Input entry.

    Returns:
        Tuple[str, ...]: Computed result.
    """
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
    """Return issues for one launcher profile.

    Args:
        entry (ToolStackRegistryEntry): Input entry.
        profile (ToolStackLauncherProfile): Input profile.
        multiple_profiles (bool): Input multiple profiles.
        seen_targets (set): Input seen targets.
        seen_variants (set): Input seen variants.

    Returns:
        Tuple[str, ...]: Computed result.
    """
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
    """Return target/variant uniqueness issues for one launcher profile.

    Args:
        entry (ToolStackRegistryEntry): Input entry.
        profile (ToolStackLauncherProfile): Input profile.
        multiple_profiles (bool): Input multiple profiles.
        seen_targets (set): Input seen targets.
        seen_variants (set): Input seen variants.

    Returns:
        Tuple[str, ...]: Computed result.
    """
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
    """Return action-contract issues for one launcher profile.

    Args:
        entry (ToolStackRegistryEntry): Input entry.
        profile (ToolStackLauncherProfile): Input profile.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    issues = []
    if profile.passthrough_actions and profile.actions:
        issues.append(
            f'stack `{entry.name}` launcher profile `{profile.target}` must not mix passthrough_actions with actions'
        )
    if not profile.passthrough_actions and not profile.actions:
        issues.append(
            f'stack `{entry.name}` launcher profile `{profile.target}` must declare actions'
        )
    action_names = {action.strip().lower() for action in profile.actions if action.strip()}
    for alias, action in profile.action_aliases:
        if action_names and action.strip().lower() not in action_names:
            issues.append(
                f'stack `{entry.name}` alias `{alias}` references undeclared action `{action}`'
            )
    return tuple(issues)


def _validate_tool_stack_posture(entry: ToolStackRegistryEntry) -> Tuple[str, ...]:
    """Return tier/proof-lane issues for one tool stack entry.

    Args:
        entry (ToolStackRegistryEntry): Input entry.

    Returns:
        Tuple[str, ...]: Computed result.
    """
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
    """Return normalized registry entries.

    Args:
        raw (object): Candidate ``stack`` payload from the policy file.

    Returns:
        Tuple[ToolStackRegistryEntry, ...]: Normalized registry entries in source order.

    Raises:
        TypeError: Raised when the payload shape or field types are invalid.
        ValueError: Raised when semantic registry invariants are violated.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected stack list, got {type(raw).__name__}')
    entries = []
    seen_names = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected stack list[dict], got {type(item).__name__}')
        entry_mapping = cast(Dict[str, object], item)
        name = _as_string(entry_mapping.get('name', ''), field='stack.name')
        if name in seen_names:
            raise ValueError(f'Duplicate tool stack `{name}`')
        seen_names.add(name)
        area = _as_string(entry_mapping.get('area', ''), field=f'stack[{name}].area')
        tier = _as_string(entry_mapping.get('tier', ''), field=f'stack[{name}].tier')
        if tier not in TOOL_STACK_POLICY_ALLOWED_TIERS:
            allowed = ', '.join(TOOL_STACK_POLICY_ALLOWED_TIERS)
            raise ValueError(f'stack `{name}` tier must be one of: {allowed}')
        proof_lane = _as_string(
            entry_mapping.get('proof_lane', ''),
            field=f'stack[{name}].proof_lane',
        )
        if proof_lane not in TOOL_STACK_POLICY_ALLOWED_PROOF_LANES:
            allowed = ', '.join(TOOL_STACK_POLICY_ALLOWED_PROOF_LANES)
            raise ValueError(f'stack `{name}` proof_lane must be one of: {allowed}')
        default_enabled = entry_mapping.get('default_enabled')
        if not isinstance(default_enabled, bool):
            raise TypeError(
                f'stack `{name}` default_enabled must be bool, got {type(default_enabled).__name__}'
            )
        readme = _as_string(
            entry_mapping.get('readme', ''),
            field=f'stack[{name}].readme',
            allow_empty=True,
            normalize_paths=True,
        )
        compose = _as_string_tuple(
            entry_mapping.get('compose', []),
            field=f'stack[{name}].compose',
            normalize_paths=True,
        )
        launcher = _as_string(entry_mapping.get('launcher', ''), field=f'stack[{name}].launcher')
        if launcher not in TOOL_STACK_POLICY_ALLOWED_LAUNCHERS:
            allowed = ', '.join(TOOL_STACK_POLICY_ALLOWED_LAUNCHERS)
            raise ValueError(f'stack `{name}` launcher must be one of: {allowed}')
        launcher_profiles = _as_launcher_profiles(
            entry_mapping.get('launcher_profile', []),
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


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global TOOL_STACK_REGISTRY  # noqa: PLW0603
    TOOL_STACK_REGISTRY = _as_entries(payload['stack'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=TOOL_STACK_REGISTRY_POLICY_ENV,
    default_rel=TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
