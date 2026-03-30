"""Operate tracked tool stacks from the canonical registry."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.cli.runtime import CLIError
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import resolve_tools_env_cli_file
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_compose_metadata import compose_project_name
from di_effect_tooling.repo.tool_stack_registry_policy import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack_registry_policy import ToolStackLauncherProfile
from di_effect_tooling.repo.tool_stack_registry_policy import ToolStackRegistryEntry
from di_effect_tooling.repo.tool_stack_runtime_surface import ToolStackRuntimeSurface
from di_effect_tooling.repo.tool_stack_runtime_surface import tool_stack_compose_variant_name
from di_effect_tooling.repo.tool_stack_runtime_surface import tool_stack_runtime_surface

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'main',
]

_STACK_REGISTRY = cast(Tuple[ToolStackRegistryEntry, ...], TOOL_STACK_REGISTRY)

# ============================================================================
# Types and Constants
# ============================================================================

_PASSTHROUGH_CONTEXT = {
    'allow_extra_args': True,
    'ignore_unknown_options': True,
}
_HELP_TOKENS = frozenset({'-h', '--help', 'help'})


@frozen
class ComposeVariant:
    """Resolved compose variant for one stack."""

    name: str
    path: str
    project_name: str


@frozen
class StackCommand:
    """Resolved stack command."""

    stack: str
    action: str
    launcher: str
    variant: Optional[str]
    argv: Tuple[str, ...]


# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Operate tracked tool stacks from the canonical registry.', add_completion=False
)


@app.command('list')
def list_stacks(
    area: Optional[str] = typer.Option(None, '--area', help='Filter by registry area.'),
    tier: Optional[str] = typer.Option(None, '--tier', help='Filter by support tier.'),
    enabled_only: bool = typer.Option(
        False,
        '--enabled-only',
        help='Show only default-enabled stacks.',
    ),
) -> int:
    """List tracked tool stacks and their operational surfaces."""
    area_filter = str(area or '').strip().lower()
    tier_filter = str(tier or '').strip().lower()
    matched = []
    for entry in _STACK_REGISTRY:
        if area_filter and entry.area.lower() != area_filter:
            continue
        if tier_filter and entry.tier.lower() != tier_filter:
            continue
        if enabled_only and not entry.default_enabled:
            continue
        matched.append(entry)
    sections = _stack_list_report_sections(
        tuple(matched),
        area_filter=area_filter,
        tier_filter=tier_filter,
        enabled_only=enabled_only,
    )
    emit_report(
        render_report_payload('Tool Stacks', sections),
        report_type='tool_stack_list',
        report_title='Tool Stacks',
        report_sections=sections,
    )
    return 0


@app.command()
def show(stack: str = typer.Argument(..., help='Tool stack name.')) -> int:
    """Show one tracked tool stack and its canonical runtime surface."""
    root = repo_root()
    entry = _resolve_stack_entry(stack)
    surface = tool_stack_runtime_surface(entry)
    title = 'Tool Stack: {0}'.format(entry.name)
    sections = _stack_detail_report_sections(entry, surface, root)
    emit_report(
        render_report_payload(title, sections),
        report_type='tool_stack_detail',
        report_title=title,
        report_sections=sections,
    )
    return 0


@app.command(context_settings=_PASSTHROUGH_CONTEXT)
def command(
    ctx: typer.Context,
    stack: str = typer.Argument(..., help='Tool stack name.'),
    action: str = typer.Argument(..., help='Stack action or subcommand.'),
    variant: Optional[str] = typer.Option(
        None,
        '--variant',
        '-v',
        help='Compose/runtime variant for stacks that expose multiple variants.',
    ),
) -> int:
    """Print the resolved command for one stack action."""
    resolved = _resolve_stack_command(
        stack,
        action,
        variant=variant,
        extra_args=_normalize_remainder(list(ctx.args)),
    )
    emit_line(_format_command(resolved.argv))
    return 0


@app.command(context_settings=_PASSTHROUGH_CONTEXT)
def run(
    ctx: typer.Context,
    stack: str = typer.Argument(..., help='Tool stack name.'),
    action: str = typer.Argument(..., help='Stack action or subcommand.'),
    variant: Optional[str] = typer.Option(
        None,
        '--variant',
        '-v',
        help='Compose/runtime variant for stacks that expose multiple variants.',
    ),
) -> int:
    """Execute one resolved stack action."""
    resolved = _resolve_stack_command(
        stack,
        action,
        variant=variant,
        extra_args=_normalize_remainder(list(ctx.args)),
    )
    return run_command(resolved.argv, cwd=repo_root()).returncode


@app.command(context_settings=_PASSTHROUGH_CONTEXT)
def up(
    ctx: typer.Context,
    stack: str = typer.Argument(..., help='Tool stack name.'),
    variant: Optional[str] = typer.Option(
        None,
        '--variant',
        '-v',
        help='Compose/runtime variant for stacks that expose multiple variants.',
    ),
) -> int:
    """Run the canonical start action for one stack."""
    return _execute_convenience_action(
        stack,
        'up',
        variant=variant,
        extra_args=_normalize_remainder(list(ctx.args)),
    )


@app.command(context_settings=_PASSTHROUGH_CONTEXT)
def down(
    ctx: typer.Context,
    stack: str = typer.Argument(..., help='Tool stack name.'),
    variant: Optional[str] = typer.Option(
        None,
        '--variant',
        '-v',
        help='Compose/runtime variant for stacks that expose multiple variants.',
    ),
) -> int:
    """Run the canonical stop action for one stack."""
    return _execute_convenience_action(
        stack,
        'down',
        variant=variant,
        extra_args=_normalize_remainder(list(ctx.args)),
    )


@app.command(context_settings=_PASSTHROUGH_CONTEXT)
def ps(
    ctx: typer.Context,
    stack: str = typer.Argument(..., help='Tool stack name.'),
    variant: Optional[str] = typer.Option(
        None,
        '--variant',
        '-v',
        help='Compose/runtime variant for stacks that expose multiple variants.',
    ),
) -> int:
    """Run the canonical status action for one stack."""
    return _execute_convenience_action(
        stack,
        'ps',
        variant=variant,
        extra_args=_normalize_remainder(list(ctx.args)),
    )


# ============================================================================
# Helpers
# ============================================================================


def _stack_list_report_sections(
    entries: Sequence[ToolStackRegistryEntry],
    *,
    area_filter: str,
    tier_filter: str,
    enabled_only: bool,
) -> List[dict]:
    """Build structured tool-stack list report sections."""
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Area', area_filter or 'all'),
                ('Tier', tier_filter or 'all'),
                ('Enabled only', enabled_only),
                ('Matched', len(entries)),
            ],
        )
    ]
    if entries:
        sections.append(
            section_payload(
                'Stacks',
                bullets=[_stack_list_item(entry) for entry in entries],
            )
        )
    else:
        sections.append(
            section_payload(
                'Stacks',
                body=['No tool stacks matched the requested filters.'],
            )
        )
    return sections


def _stack_list_item(entry: ToolStackRegistryEntry) -> str:
    """Return one concise stack summary for human-facing list output."""
    return (
        '{name}: area={area}; tier={tier}; proof={proof_lane}; enabled={enabled}; '
        'launcher={launcher}; variants={variants}'
    ).format(
        name=entry.name,
        area=entry.area,
        tier=entry.tier,
        proof_lane=entry.proof_lane,
        enabled='yes' if entry.default_enabled else 'no',
        launcher=_stack_launcher(entry),
        variants=len(entry.compose),
    )


def _stack_detail_report_sections(
    entry: ToolStackRegistryEntry,
    surface: ToolStackRuntimeSurface,
    root: Path,
) -> List[dict]:
    """Build structured detail output for one tracked tool stack."""
    env_file = resolve_tools_env_cli_file(root, None)
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Area', entry.area),
                ('Tier', entry.tier),
                ('Proof lane', entry.proof_lane),
                ('Default enabled', entry.default_enabled),
                ('Launcher', surface.launcher),
            ],
        ),
        section_payload(
            'Files',
            rows=[
                ('Readme', _relative_path(root / entry.readme, root)),
                (
                    'Env file',
                    _relative_path(env_file, root) if env_file is not None else 'missing',
                ),
            ],
        ),
    ]
    if surface.unified_launcher and surface.launcher != 'compose' and surface.launcher_profiles:
        sections.append(
            section_payload(
                'Launcher Profiles',
                bullets=[
                    _launcher_profile_summary(profile) for profile in surface.launcher_profiles
                ],
            )
        )
    if entry.compose:
        sections.append(
            section_payload(
                'Compose Variants',
                rows=[
                    (
                        variant.name,
                        'project={project} file={path}'.format(
                            project=variant.project_name,
                            path=variant.path,
                        ),
                    )
                    for variant in _compose_variants(entry, root)
                ],
            )
        )
    else:
        sections.append(section_payload('Compose Variants', body=['none']))
    sections.append(
        section_payload(
            'Operations',
            body=[_operations_summary(entry)],
        )
    )
    example = _example_usage(entry)
    if example:
        sections.append(section_payload('Example', body=[example]))
    return sections


def _resolve_stack_command(
    stack: str,
    action: str,
    *,
    variant: Optional[str],
    extra_args: Sequence[str],
) -> StackCommand:
    """Resolve one tracked tool stack action to an executable command."""
    entry = _resolve_stack_entry(stack)
    surface = tool_stack_runtime_surface(entry)
    action_value = str(action).strip()
    if not action_value:
        raise CLIError('Tool stack action must be non-empty.', exit_code=2)
    if surface.launcher in {'runtime-manager', 'module', 'script'}:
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
    message = 'Tool stack `{0}` has no executable launcher. See {1}.'.format(
        entry.name,
        entry.readme,
    )
    raise CLIError(message)


def _execute_convenience_action(
    stack: str,
    action: str,
    *,
    variant: Optional[str],
    extra_args: Sequence[str],
) -> int:
    """Execute one convenience action."""
    entry = _resolve_stack_entry(stack)
    resolved_extra = list(extra_args)
    if action == 'up' and _stack_launcher(entry) == 'compose' and not resolved_extra:
        resolved_extra = ['-d']
    resolved = _resolve_stack_command(
        entry.name,
        action,
        variant=variant,
        extra_args=resolved_extra,
    )
    return run_command(resolved.argv, cwd=repo_root()).returncode


def _resolve_stack_entry(stack: str) -> ToolStackRegistryEntry:
    """Return one tracked stack entry by normalized name."""
    normalized = _normalize_stack_key(stack)
    for entry in _STACK_REGISTRY:
        if _normalize_stack_key(entry.name) == normalized:
            return entry
    message = 'Unknown tool stack `{0}`. Expected one of: {1}'.format(
        stack,
        ', '.join(entry.name for entry in _STACK_REGISTRY),
    )
    raise CLIError(message, exit_code=2)


def _resolve_delegated_launcher_command(
    entry: ToolStackRegistryEntry,
    surface: ToolStackRuntimeSurface,
    action: str,
    *,
    variant: Optional[str],
    extra_args: Sequence[str],
) -> StackCommand:
    """Resolve one delegated launcher command from its declared profile."""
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
    """Return the selected launcher profile and resolved variant name."""
    profiles = tuple(surface.launcher_profiles)
    if not profiles:
        message = 'Tool stack `{0}` launcher declares no profiles.'.format(entry.name)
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
    """Return accepted variant keys for a single-profile launcher."""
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
    """Return a standard variant guidance message."""
    expected = ', '.join(surface.variant_names)
    if missing:
        return 'Tool stack `{0}` has multiple variants: {1}. Pass --variant.'.format(
            entry.name,
            expected,
        )
    return 'Tool stack `{0}` variants: {1}.'.format(entry.name, expected)


def _canonicalize_profile_action(action: str, profile: ToolStackLauncherProfile) -> str:
    """Return the canonical action token for one launcher profile."""
    action_value = action.strip()
    action_key = action_value.lower()
    alias_map = {
        str(alias).strip().lower(): str(target).strip()
        for alias, target in profile.action_aliases
        if str(alias).strip() and str(target).strip()
    }
    if action_key in alias_map:
        return alias_map[action_key]
    if profile.passthrough_actions:
        return action_value
    action_map = {
        str(candidate).strip().lower(): str(candidate).strip()
        for candidate in profile.actions
        if str(candidate).strip()
    }
    return action_map.get(action_key, action_value)


def _ensure_profile_action_allowed(
    entry: ToolStackRegistryEntry,
    profile: ToolStackLauncherProfile,
    action: str,
    variant: Optional[str],
) -> None:
    """Raise when one curated launcher profile rejects an action."""
    allowed_actions = tuple(str(item).strip() for item in profile.actions if str(item).strip())
    allowed_keys = {_normalize_action_key(item): item for item in allowed_actions}
    if _normalize_action_key(action) in allowed_keys:
        return
    scope = 'variant `{0}`'.format(variant) if variant else 'launcher target'
    supported_actions = tuple(sorted(allowed_actions, key=str.lower))
    message = 'Tool stack `{0}` {1} supports: {2}'.format(
        entry.name,
        scope,
        ', '.join(supported_actions),
    )
    raise CLIError(message, exit_code=2)


def _delegated_help_argv(launcher: str, target: str) -> Tuple[str, ...]:
    """Return help argv for one delegated launcher target."""
    if launcher == 'script':
        root = repo_root()
        return (sys.executable, _relative_path(root / target, root), '--help')
    return tuple(build_module_command(target, '--help'))


def _build_delegated_launcher_argv(
    launcher: str,
    profile: ToolStackLauncherProfile,
    *,
    action: str,
    extra_args: Sequence[str],
) -> Tuple[str, ...]:
    """Return argv for one delegated launcher profile."""
    command_args = []
    if profile.forward_action:
        command_args.append(action)
    command_args.extend(profile.default_args)
    command_args.extend(extra_args)
    if launcher == 'script':
        root = repo_root()
        return (sys.executable, _relative_path(root / profile.target, root), *command_args)
    return tuple(build_module_command(profile.target, *command_args))


def _resolve_compose_command(
    entry: ToolStackRegistryEntry,
    action: str,
    *,
    variant: Optional[str],
    extra_args: Sequence[str],
) -> StackCommand:
    """Resolve one compose-backed stack command."""
    root = repo_root()
    env_file = resolve_tools_env_cli_file(root, None)
    if env_file is None:
        message = 'Tools env file not found. Expected {0} or {1}.'.format(
            TOOLS_ENV_LOCAL_REL,
            TOOLS_ENV_EXAMPLE_REL,
        )
        raise CLIError(message)
    compose_variant = _resolve_compose_variant(entry, root, variant)
    action_key = action.strip()
    argv = [
        'docker',
        'compose',
        '--env-file',
        _relative_path(env_file, root),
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
    """Resolve one compose variant for a tracked stack."""
    variants = _compose_variants(entry, root)
    if not variants:
        message = 'Tool stack `{0}` has no compose variants.'.format(entry.name)
        raise CLIError(message, exit_code=2)
    variant_key = _normalize_variant_key(variant or '')
    if not variant_key:
        if len(variants) == 1:
            return variants[0]
        message = 'Tool stack `{0}` has multiple compose variants: {1}. Pass --variant.'.format(
            entry.name,
            ', '.join(item.name for item in variants),
        )
        raise CLIError(message, exit_code=2)
    if variant_key == 'default':
        return variants[0]
    for item in variants:
        if _normalize_variant_key(item.name) == variant_key:
            return item
    message = 'Unknown variant `{0}` for stack `{1}`. Expected one of: {2}'.format(
        variant,
        entry.name,
        ', '.join(item.name for item in variants),
    )
    raise CLIError(message, exit_code=2)


def _compose_variants(entry: ToolStackRegistryEntry, root: Path) -> Tuple[ComposeVariant, ...]:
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
            message = 'Compose file not found for stack `{0}`: {1}'.format(
                entry.name,
                compose_rel,
            )
            raise CLIError(message)
        variant_name = (
            variant_overrides[index]
            if index < len(variant_overrides)
            else _compose_variant_name(compose_rel, entry.name)
        )
        variants.append(
            ComposeVariant(
                name=variant_name,
                path=compose_rel,
                project_name=compose_project_name(
                    compose_rel,
                    fallback='di-effect-{0}'.format((variant_name or entry.name).replace('_', '-')),
                    root=root,
                ),
            )
        )
    return tuple(variants)


def _compose_variant_name(compose_rel: str, stack_name: str) -> str:
    """Return a stable variant name from one compose path."""
    return tool_stack_compose_variant_name(compose_rel, stack_name)


def _stack_launcher(entry: ToolStackRegistryEntry) -> str:
    """Return the launcher kind for one tracked stack."""
    return tool_stack_runtime_surface(entry).launcher


def _operations_summary(entry: ToolStackRegistryEntry) -> str:
    """Return a short operations summary for one stack."""
    surface = tool_stack_runtime_surface(entry)
    if surface.launcher == 'compose':
        return (
            'use `run`/`command` for any docker compose subcommand; `up`, `down`, and `ps` are '
            'convenience wrappers. Multi-variant stacks require --variant.'
        )
    if not surface.unified_launcher:
        return 'readme-only stack surface.'
    if len(surface.launcher_profiles) > 1:
        variants = ', '.join(surface.variant_names)
        return 'variant-specific delegated launcher profiles: {0}. Use `show` to inspect targets and actions.'.format(
            variants
        )
    profile = surface.launcher_profiles[0]
    if profile.passthrough_actions:
        example_actions = ', '.join(profile.example_actions)
        if example_actions:
            return 'forwards positional commands to `{0}`; example actions: {1}.'.format(
                profile.target,
                example_actions,
            )
        return 'forwards positional commands to `{0}`.'.format(profile.target)
    action_list = ', '.join(profile.actions)
    alias_text = _format_profile_aliases(profile)
    suffix = ' action token is not forwarded to the target.' if not profile.forward_action else ''
    if alias_text:
        return 'uses `{0}` with actions: {1}; aliases: {2}.{3}'.format(
            profile.target,
            action_list,
            alias_text,
            suffix,
        )
    return 'uses `{0}` with actions: {1}.{2}'.format(profile.target, action_list, suffix)


def _example_usage(entry: ToolStackRegistryEntry) -> str:
    """Return one canonical example usage line."""
    surface = tool_stack_runtime_surface(entry)
    if surface.launcher == 'compose':
        if len(surface.variant_names) > 1:
            variant = surface.variant_names[0]
            return 'python -m di_effect_tooling.tools.stacks up {0} --variant {1}'.format(
                entry.name,
                variant,
            )
        return 'python -m di_effect_tooling.tools.stacks up {0}'.format(entry.name)
    if not surface.unified_launcher or not surface.launcher_profiles:
        return ''
    profile = surface.launcher_profiles[0]
    action = _profile_example_action(profile)
    if not action:
        return ''
    if len(surface.variant_names) > 1 and profile.variant:
        return 'python -m di_effect_tooling.tools.stacks run {0} {1} --variant {2}'.format(
            entry.name,
            action,
            profile.variant,
        )
    return 'python -m di_effect_tooling.tools.stacks run {0} {1}'.format(entry.name, action)


def _launcher_profile_summary(profile: ToolStackLauncherProfile) -> str:
    """Return a readable launcher-profile summary."""
    label = 'variant={0} '.format(profile.variant) if profile.variant else ''
    mode = 'passthrough' if profile.passthrough_actions else 'declared'
    actions = ','.join(profile.actions) if profile.actions else '-'
    aliases = _format_profile_aliases(profile) or '-'
    default_args = ' '.join(profile.default_args) if profile.default_args else '-'
    example_actions = ','.join(profile.example_actions) if profile.example_actions else '-'
    forward_action = 'yes' if profile.forward_action else 'no'
    return (
        '{0}target={1} mode={2} actions={3} aliases={4} default_args={5} '
        'examples={6} forward_action={7}'
    ).format(
        label,
        profile.target,
        mode,
        actions,
        aliases,
        default_args,
        example_actions,
        forward_action,
    )


def _format_profile_aliases(profile: ToolStackLauncherProfile) -> str:
    """Return formatted action aliases for one launcher profile."""
    if not profile.action_aliases:
        return ''
    return ', '.join('{0}->{1}'.format(alias, action) for alias, action in profile.action_aliases)


def _profile_example_action(profile: ToolStackLauncherProfile) -> str:
    """Return the preferred example action for one launcher profile."""
    if profile.example_actions:
        return profile.example_actions[0]
    if profile.actions:
        return profile.actions[0]
    return ''


def _normalize_remainder(raw_args: Sequence[str]) -> Tuple[str, ...]:
    """Normalize passthrough remainder captured by Typer."""
    remainder = list(raw_args)
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return tuple(remainder)


def _normalize_stack_key(value: str) -> str:
    """Normalize stack keys for flexible matching."""
    return str(value or '').strip().lower().replace('-', '_')


def _normalize_variant_key(value: str) -> str:
    """Normalize variant keys for flexible matching."""
    return str(value or '').strip().lower().replace('_', '-')


def _normalize_action_key(value: str) -> str:
    """Normalize action keys for flexible matching."""
    return str(value or '').strip().lower()


def _relative_path(path: Optional[Path], root: Path) -> str:
    """Return repo-relative POSIX path when possible."""
    if path is None:
        return ''
    candidate = path.resolve()
    try:
        return candidate.relative_to(root).as_posix()
    except ValueError:
        return str(candidate)


def _format_command(argv: Sequence[str]) -> str:
    """Format one argv for display."""
    return subprocess.list2cmdline(list(argv)) if argv else ''


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
