"""Private report helpers for the tool-stacks CLI.

Responsibility: render structured list/detail sections for tracked tool stacks.
Usage: import from `di_effect_tooling.tools.stacks.command` only.
Boundary: report-section composition only; CLI binding and process execution stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.repo.env.resolution import resolve_tools_env_cli_file
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.tool_stack.catalog import ToolStackLauncherProfile
from di_effect_tooling.repo.tool_stack.catalog import ToolStackRegistryEntry
from di_effect_tooling.repo.tool_stack.runtime_surface import ToolStackRuntimeSurface
from di_effect_tooling.repo.tool_stack.runtime_surface import tool_stack_runtime_surface

from .resolution import compose_variants
from .resolution import relative_path
from .resolution import stack_launcher

# ============================================================================
# Public API
# ============================================================================


def build_stack_list_report_sections(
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


def build_stack_detail_report_sections(
    entry: ToolStackRegistryEntry,
    root: Path,
) -> List[dict]:
    """Build structured detail output for one tracked tool stack."""
    return _stack_detail_report_sections(
        entry,
        surface=tool_stack_runtime_surface(entry),
        root=root,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _stack_list_item(entry: ToolStackRegistryEntry) -> str:
    return (
        '{name}: area={area}; tier={tier}; proof={proof_lane}; enabled={enabled}; '
        'launcher={launcher}; variants={variants}'
    ).format(
        name=entry.name,
        area=entry.area,
        tier=entry.tier,
        proof_lane=entry.proof_lane,
        enabled='yes' if entry.default_enabled else 'no',
        launcher=stack_launcher(entry),
        variants=len(entry.compose),
    )


def _stack_detail_report_sections(
    entry: ToolStackRegistryEntry,
    surface: ToolStackRuntimeSurface,
    root: Path,
) -> List[dict]:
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
                ('Readme', relative_path(root / entry.readme, root)),
                (
                    'Env file',
                    relative_path(env_file, root) if env_file is not None else 'missing',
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
                        f'project={variant.project_name} file={variant.path}',
                    )
                    for variant in compose_variants(entry, root)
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


def _operations_summary(entry: ToolStackRegistryEntry) -> str:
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
        return f'variant-specific command profiles: {variants}. Use `show` to inspect targets and actions.'
    profile = surface.launcher_profiles[0]
    if profile.passthrough_actions:
        example_actions = ', '.join(profile.example_actions)
        if example_actions:
            return f'forwards positional commands to `{profile.target}`; example actions: {example_actions}.'
        return f'forwards positional commands to `{profile.target}`.'
    action_list = ', '.join(profile.actions)
    return f'uses `{profile.target}` with actions: {action_list}.'


def _example_usage(entry: ToolStackRegistryEntry) -> str:
    surface = tool_stack_runtime_surface(entry)
    if surface.launcher == 'compose':
        if len(surface.variant_names) > 1:
            variant = surface.variant_names[0]
            return build_command_plane_tool_text(
                'tools.stacks',
                'up',
                entry.name,
                '--variant',
                variant,
            )
        return build_command_plane_tool_text('tools.stacks', 'up', entry.name)
    if not surface.unified_launcher or not surface.launcher_profiles:
        return ''
    profile = surface.launcher_profiles[0]
    action = _profile_example_action(profile)
    if not action:
        return ''
    if len(surface.variant_names) > 1 and profile.variant:
        return build_command_plane_tool_text(
            'tools.stacks',
            'run',
            entry.name,
            action,
            '--variant',
            profile.variant,
        )
    return build_command_plane_tool_text('tools.stacks', 'run', entry.name, action)


def _launcher_profile_summary(profile: ToolStackLauncherProfile) -> str:
    label = f'variant={profile.variant} ' if profile.variant else ''
    mode = 'passthrough' if profile.passthrough_actions else 'declared'
    actions = ','.join(profile.actions) if profile.actions else '-'
    default_args = ' '.join(profile.default_args) if profile.default_args else '-'
    example_actions = ','.join(profile.example_actions) if profile.example_actions else '-'
    return (
        f'{label}target={profile.target} mode={mode} actions={actions} default_args={default_args} '
        f'examples={example_actions}'
    )


def _profile_example_action(profile: ToolStackLauncherProfile) -> str:
    if profile.example_actions:
        return profile.example_actions[0]
    if profile.actions:
        return profile.actions[0]
    return ''
