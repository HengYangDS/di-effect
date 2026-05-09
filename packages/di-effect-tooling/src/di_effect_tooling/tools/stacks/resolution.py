"""Tool-stack command resolution helpers.

Responsibility: resolve tracked stack operations into concrete launcher argv payloads.
Usage: import from ``di_effect_tooling.tools.stacks.command`` or sibling reporting helpers.
Boundary: command and path resolution only; command execution and report emission stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
import subprocess
from pathlib import Path
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env.resolution import resolve_tools_env_cli_file
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.tool_stack.catalog import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack.catalog import ToolStackLauncherProfile
from di_effect_tooling.repo.tool_stack.catalog import ToolStackRegistryEntry
from di_effect_tooling.repo.tool_stack.compose.identity import compose_project_name
from di_effect_tooling.repo.tool_stack.runtime_surface import ToolStackRuntimeSurface
from di_effect_tooling.repo.tool_stack.runtime_surface import tool_stack_compose_variant_name
from di_effect_tooling.repo.tool_stack.runtime_surface import tool_stack_runtime_surface

from .models import ComposeVariant
from .models import StackCommand

# ============================================================================
# Public API
# ============================================================================


def resolve_stack_command(
    stack: str,
    action: str,
    *,
    variant: Optional[str],
    extra_args: Sequence[str],
) -> StackCommand:
    """Resolve one tracked tool stack action to an executable command."""
    entry = resolve_stack_entry(stack)
    surface = tool_stack_runtime_surface(entry)
    action_value = str(action).strip()
    if not action_value:
        raise CLIError('Tool stack action must be non-empty.', exit_code=2)
    if surface.launcher == 'command':
        return _resolve_delegated_launcher_command(
            entry,
            surface,
            action_value,
            variant=variant,
            extra_args=extra_args,
        )
    if surface.launcher == 'compose':
        return _resolve_compose_command(
            entry,
            action_value,
            variant=variant,
            extra_args=extra_args,
        )
    message = f'Tool stack `{entry.name}` has no executable launcher. See {entry.readme}.'
    raise CLIError(message)


def resolve_stack_entry(stack: str) -> ToolStackRegistryEntry:
    """Return one tracked stack entry by normalized name."""
    normalized = _normalize_stack_key(stack)
    for entry in TOOL_STACK_REGISTRY:
        if _normalize_stack_key(entry.name) == normalized:
            return entry
    message = 'Unknown tool stack `{}`. Expected one of: {}'.format(
        stack,
        ', '.join(entry.name for entry in TOOL_STACK_REGISTRY),
    )
    raise CLIError(message, exit_code=2)


def compose_variants(entry: ToolStackRegistryEntry, root: Path) -> Tuple[ComposeVariant, ...]:
    """Return compose variants for one stack."""
    surface = tool_stack_runtime_surface(entry)
    variant_overrides = (
        tuple(surface.variant_names)
        if surface.launcher != 'compose' and len(surface.variant_names) == len(entry.compose)
        else ()
    )
    variants = []
    for index, compose_rel in enumerate(entry.compose):
        compose_path = root / compose_rel
        if not compose_path.is_file():
            message = f'Compose file not found for stack `{entry.name}`: {compose_rel}'
            raise CLIError(message)
        variant_name = (
            variant_overrides[index]
            if index < len(variant_overrides)
            else tool_stack_compose_variant_name(compose_rel, entry.name)
        )
        variants.append(
            ComposeVariant(
                name=variant_name,
                path=compose_rel,
                project_name=compose_project_name(
                    compose_rel,
                    fallback='di-effect-{}'.format((variant_name or entry.name).replace('_', '-')),
                    root=root,
                ),
            )
        )
    return tuple(variants)


def stack_launcher(entry: ToolStackRegistryEntry) -> str:
    """Return the launcher kind for one tracked stack."""
    return tool_stack_runtime_surface(entry).launcher


def normalize_remainder(raw_args: Sequence[str]) -> Tuple[str, ...]:
    """Normalize passthrough remainder captured by Typer."""
    remainder = list(raw_args)
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return tuple(remainder)


def relative_path(path: Optional[Path], root: Path) -> str:
    """Return one repo-relative POSIX path when possible."""
    if path is None:
        return ''
    candidate = path.resolve()
    try:
        return candidate.relative_to(root).as_posix()
    except ValueError:
        return str(candidate)


def format_command(argv: Sequence[str]) -> str:
    """Format one argv for display."""
    return subprocess.list2cmdline(list(argv)) if argv else ''


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_delegated_launcher_command(
    entry: ToolStackRegistryEntry,
    surface: ToolStackRuntimeSurface,
    action: str,
    *,
    variant: Optional[str],
    extra_args: Sequence[str],
) -> StackCommand:
    profile, resolved_variant = _resolve_launcher_profile(entry, surface, variant)
    action_key = action.strip()
    if action_key.lower() in _HELP_TOKENS:
        argv = _delegated_help_argv(surface.launcher, profile.target)
        return StackCommand(
            stack=entry.name,
            action='help',
            launcher=surface.launcher,
            variant=resolved_variant,
            argv=argv,
        )
    canonical_action = _canonicalize_profile_action(action_key, profile)
    if not profile.passthrough_actions:
        _ensure_profile_action_allowed(
            entry,
            profile,
            canonical_action,
            resolved_variant,
        )
    argv = _build_delegated_launcher_argv(
        surface.launcher,
        profile,
        action=canonical_action,
        extra_args=extra_args,
    )
    return StackCommand(
        stack=entry.name,
        action=canonical_action,
        launcher=surface.launcher,
        variant=resolved_variant,
        argv=argv,
    )


def _resolve_launcher_profile(
    entry: ToolStackRegistryEntry,
    surface: ToolStackRuntimeSurface,
    variant: Optional[str],
) -> Tuple[ToolStackLauncherProfile, Optional[str]]:
    profiles = tuple(surface.launcher_profiles)
    if not profiles:
        message = f'Tool stack `{entry.name}` launcher declares no profiles.'
        raise CLIError(message)
    variant_key = _normalize_variant_key(variant or '')
    if len(profiles) == 1:
        profile = profiles[0]
        resolved_variant = profile.variant or None
        if variant_key and variant_key not in _single_profile_variant_keys(entry, profile):
            raise CLIError(
                _unknown_variant_message(entry, surface),
                exit_code=2,
            )
        return profile, resolved_variant
    if not variant_key:
        raise CLIError(
            _unknown_variant_message(entry, surface, missing=True),
            exit_code=2,
        )
    if variant_key == 'default':
        profile = profiles[0]
        return profile, profile.variant or None
    for profile in profiles:
        if _normalize_variant_key(profile.variant) == variant_key:
            return profile, profile.variant or None
    raise CLIError(
        _unknown_variant_message(entry, surface),
        exit_code=2,
    )


def _single_profile_variant_keys(
    entry: ToolStackRegistryEntry,
    profile: ToolStackLauncherProfile,
) -> frozenset:
    keys = {'default', _normalize_stack_key(entry.name), _normalize_variant_key(entry.name)}
    if profile.variant:
        keys.add(_normalize_variant_key(profile.variant))
    return frozenset(token for token in keys if token)


def _unknown_variant_message(
    entry: ToolStackRegistryEntry,
    surface: ToolStackRuntimeSurface,
    *,
    missing: bool = False,
) -> str:
    expected = ', '.join(surface.variant_names)
    if missing:
        return f'Tool stack `{entry.name}` has multiple variants: {expected}. Pass --variant.'
    return f'Tool stack `{entry.name}` variants: {expected}.'


def _canonicalize_profile_action(action: str, profile: ToolStackLauncherProfile) -> str:
    action_value = action.strip()
    if profile.passthrough_actions:
        return action_value
    action_map = {
        str(candidate).strip().lower(): str(candidate).strip()
        for candidate in profile.actions
        if str(candidate).strip()
    }
    return action_map.get(action_value.lower(), action_value)


def _ensure_profile_action_allowed(
    entry: ToolStackRegistryEntry,
    profile: ToolStackLauncherProfile,
    action: str,
    variant: Optional[str],
) -> None:
    allowed_actions = tuple(str(item).strip() for item in profile.actions if str(item).strip())
    allowed_keys = {_normalize_action_key(item): item for item in allowed_actions}
    if _normalize_action_key(action) in allowed_keys:
        return
    scope = f'variant `{variant}`' if variant else 'launcher target'
    supported_actions = tuple(sorted(allowed_actions, key=str.lower))
    message = 'Tool stack `{}` {} supports: {}'.format(
        entry.name,
        scope,
        ', '.join(supported_actions),
    )
    raise CLIError(message, exit_code=2)


def _delegated_help_argv(launcher: str, target: str) -> Tuple[str, ...]:
    if launcher != 'command':
        raise CLIError(f'Unsupported delegated launcher `{launcher}`.', exit_code=2)
    return _build_command_launcher_argv(target, ('--help',))


def _build_delegated_launcher_argv(
    launcher: str,
    profile: ToolStackLauncherProfile,
    *,
    action: str,
    extra_args: Sequence[str],
) -> Tuple[str, ...]:
    command_args = [action]
    command_args.extend(profile.default_args)
    command_args.extend(extra_args)
    if launcher != 'command':
        raise CLIError(f'Unsupported delegated launcher `{launcher}`.', exit_code=2)
    return _build_command_launcher_argv(profile.target, command_args)


def _build_command_launcher_argv(target: str, command_args: Sequence[str]) -> Tuple[str, ...]:
    tokens = tuple(shlex.split(target))
    if not tokens:
        raise CLIError('Command launcher target must be non-empty.', exit_code=2)
    if tokens[0] == COMMAND_PLANE_PUBLIC_ENTRYPOINT:
        root = repo_root()
        launcher = (
            f'./{COMMAND_PLANE_PUBLIC_ENTRYPOINT}'
            if (root / COMMAND_PLANE_PUBLIC_ENTRYPOINT).is_file()
            else COMMAND_PLANE_PUBLIC_ENTRYPOINT
        )
        tokens = (launcher, *tokens[1:])
    return (*tokens, *command_args)


def _resolve_compose_command(
    entry: ToolStackRegistryEntry,
    action: str,
    *,
    variant: Optional[str],
    extra_args: Sequence[str],
) -> StackCommand:
    root = repo_root()
    env_file = resolve_tools_env_cli_file(root, None)
    if env_file is None:
        message = (
            f'Tools env file not found. Expected {TOOLS_ENV_LOCAL_REL} or {TOOLS_ENV_EXAMPLE_REL}.'
        )
        raise CLIError(message)
    compose_variant = _resolve_compose_variant(entry, root, variant)
    action_key = action.strip()
    argv = [
        'docker',
        'compose',
        '--env-file',
        relative_path(env_file, root),
        '--project-name',
        compose_variant.project_name,
        '-f',
        compose_variant.path,
    ]
    if action_key.lower() in _HELP_TOKENS:
        argv.append('--help')
        action_value = 'help'
    else:
        argv.append(action_key)
        argv.extend(extra_args)
        action_value = action_key
    return StackCommand(
        stack=entry.name,
        action=action_value,
        launcher='compose',
        variant=compose_variant.name,
        argv=tuple(argv),
    )


def _resolve_compose_variant(
    entry: ToolStackRegistryEntry,
    root: Path,
    variant: Optional[str],
) -> ComposeVariant:
    variants = compose_variants(entry, root)
    if not variants:
        message = f'Tool stack `{entry.name}` has no compose variants.'
        raise CLIError(message, exit_code=2)
    variant_key = _normalize_variant_key(variant or '')
    if not variant_key:
        if len(variants) == 1:
            return variants[0]
        message = 'Tool stack `{}` has multiple compose variants: {}. Pass --variant.'.format(
            entry.name,
            ', '.join(item.name for item in variants),
        )
        raise CLIError(message, exit_code=2)
    if variant_key == 'default':
        return variants[0]
    for item in variants:
        if _normalize_variant_key(item.name) == variant_key:
            return item
    message = 'Unknown variant `{}` for stack `{}`. Expected one of: {}'.format(
        variant,
        entry.name,
        ', '.join(item.name for item in variants),
    )
    raise CLIError(message, exit_code=2)


def _normalize_stack_key(value: str) -> str:
    return str(value or '').strip().lower().replace('-', '_')


def _normalize_variant_key(value: str) -> str:
    return str(value or '').strip().lower().replace('_', '-')


def _normalize_action_key(value: str) -> str:
    return str(value or '').strip().lower()


# ============================================================================
# Module State
# ============================================================================

_HELP_TOKENS = frozenset({'-h', '--help', 'help'})
