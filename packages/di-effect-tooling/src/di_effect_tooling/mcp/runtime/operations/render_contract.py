"""MCP rendered-config contract check.

Responsibility: validate rendered MCP payloads for every governed assembly profile.
Usage: invoked by ``di-effect repo check mcp render`` and focused MCP contract tests.
Boundary: in-process render validation only; install, smoke execution, and host mutation live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_parsed_check_cli
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_compact_cli_args
from di_effect_tooling.mcp.runtime.assembly.load import load_mcp_assembly
from di_effect_tooling.mcp.runtime.configuration.payload.payloads import require_mcp_servers_map
from di_effect_tooling.mcp.runtime.configuration.projections.payload_rendering import (
    render_profile_payload as render_mcp_profile_payload,
)
from di_effect_tooling.mcp.runtime.operations.inspection.contract import validate_rendered_payload
from di_effect_tooling.mcp.runtime.templating.template_contract import (
    collect_memory_db_path_hygiene_issues,
)
from di_effect_tooling.mcp.runtime.templating.template_contract import (
    collect_unresolved_template_vars,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import optional_text
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'MCP render contract'

_HELP_TOKENS = ('-h', '--help', 'help')

# ============================================================================
# Definition Support
# ============================================================================

_DEFAULT_COMMAND = build_command_plane_tool_text('repo.check.mcp.render')

# ============================================================================
# Public API
# ============================================================================


def render_profile_payload(
    root: Path,
    *,
    profile: str,
    python_cmd: str,
    mcp_python: str | None = None,
    shared_config: str | None = None,
    skip_shared: bool = False,
) -> dict[str, object]:
    """Render one MCP profile payload without writing host configuration."""
    return render_mcp_profile_payload(
        root=root,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=False,
        shared_config=shared_config,
        skip_shared=skip_shared,
        profile=profile,
    )


def collect_render_contract_issues(
    root: Path,
    *,
    profiles: Sequence[str] = (),
    python_cmd: str = sys.executable,
    mcp_python: str | None = None,
    shared_config: str | None = None,
    skip_shared: bool = False,
) -> list[str]:
    """Collect rendered-config contract issues for governed MCP profiles."""
    try:
        assembly = load_mcp_assembly(root=root)
    except ConfigError as exc:
        return [f'failed to load MCP assembly: {exc}']
    selected_profiles = _resolve_profiles(assembly.contract_profiles, profiles)
    issues: list[str] = []
    for profile in selected_profiles:
        try:
            payload = render_profile_payload(
                root,
                profile=profile,
                python_cmd=python_cmd,
                mcp_python=mcp_python,
                shared_config=shared_config,
                skip_shared=skip_shared,
            )
        except (ConfigError, OSError, SystemExit, ValueError) as exc:
            issues.append(f'profile {profile}: render failed: {exc}')
            continue
        profile_issues = _collect_payload_profile_issues(
            root,
            profile=profile,
            payload=payload,
            gate_stages=assembly.gate_stages,
        )
        issues.extend(profile_issues)
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _run(parsed: dict[str, object]) -> int:
    profiles = string_sequence(parsed.get('profiles'))
    issues = collect_render_contract_issues(
        repo_root(),
        profiles=profiles,
        python_cmd=str(parsed.get('python_cmd') or sys.executable),
        mcp_python=optional_text(parsed.get('mcp_python')),
        shared_config=optional_text(parsed.get('shared_config')),
        skip_shared=bool(parsed.get('skip_shared')),
    )
    profile_text = ', '.join(profiles) if profiles else 'contract profiles'
    return emit_issue_check_outcome(
        CHECK_TITLE,
        issues=issues,
        hint=(
            'fix MCP assembly/profile component selection so every governed profile renders '
            'valid mcpServers and satisfies every gate-required server'
        ),
        success_detail=f'validated {profile_text}',
    )


def _resolve_profiles(default_profiles: Sequence[str], requested: Sequence[str]) -> tuple[str, ...]:
    selected = requested or default_profiles
    ordered: list[str] = []
    seen = set()
    for raw in selected:
        token = str(raw or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        ordered.append(token)
    return tuple(ordered)


def _collect_payload_profile_issues(
    root: Path,
    *,
    profile: str,
    payload: dict[str, object],
    gate_stages: Sequence[str],
) -> list[str]:
    issues = [f'profile {profile}: {issue}' for issue in validate_rendered_payload(payload)]
    unresolved = collect_unresolved_template_vars(payload)
    unresolved_required = [f'{path} -> ${{{name}}}' for path, name in unresolved]
    if unresolved_required:
        issues.append(
            'profile {}: unresolved template variables: {}'.format(
                profile,
                '; '.join(unresolved_required[:5]),
            )
        )
    issues.extend(
        f'profile {profile}: {issue}'
        for issue in collect_memory_db_path_hygiene_issues(payload, root=root)
    )
    issues.extend(
        _collect_gate_server_issues(
            root,
            profile=profile,
            payload=payload,
            stages=gate_stages,
        )
    )
    return issues


def _collect_gate_server_issues(
    root: Path,
    *,
    profile: str,
    payload: dict[str, object],
    stages: Sequence[str],
) -> list[str]:
    try:
        servers = require_mcp_servers_map(payload, source='rendered MCP payload')
    except (TypeError, ValueError) as exc:
        return [f'profile {profile}: {exc}']
    server_names = set(servers.keys())
    try:
        assembly = load_mcp_assembly(root=root)
    except ConfigError as exc:
        return [f'profile {profile}: failed to load MCP assembly for gates: {exc}']
    issues: list[str] = []
    for stage in stages:
        try:
            required = assembly.resolve_gate_required_servers(profile, stage)
        except ConfigError as exc:
            issues.append(f'profile {profile}: gate stage {stage}: {exc}')
            continue
        missing = [name for name in required if name not in server_names]
        if missing:
            issues.append(
                'profile {}: gate stage {} requires missing rendered server(s): {}'.format(
                    profile,
                    stage,
                    ', '.join(missing),
                )
            )
    return issues


def _parse_render_contract_args(tokens: Sequence[str]) -> object:
    parsed = parse_compact_cli_args(
        tokens,
        flag_options={'--skip-shared': ('skip_shared', True)},
        value_options={
            '--python': 'python_cmd',
            '--mcp-python': 'mcp_python',
            '--shared-config': 'shared_config',
        },
        append_value_options={'--profile': 'profiles'},
        defaults={
            'profiles': (),
            'python_cmd': sys.executable,
            'mcp_python': None,
            'shared_config': None,
            'skip_shared': False,
        },
        unsupported_option_message='unexpected argument(s): {option}',
        unexpected_argument_message='unexpected argument(s): {argument}',
    )
    if parsed.error is not None:
        return parsed.error
    return parsed.values


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    command_name: str = _DEFAULT_COMMAND,
) -> int:
    """CLI-compatible command entrypoint."""
    return run_parsed_check_cli(
        CHECK_TITLE,
        argv,
        usage=(
            f'{command_name} [--profile <name>] [--python <python>] [--mcp-python <python>] '
            '[--shared-config <path>] [--skip-shared]'
        ),
        description=(
            'Render governed MCP assembly profiles in process, validate mcpServers payload shape, '
            'template resolution, memory DB hygiene, and gate-required server coverage.'
        ),
        parse_args=_parse_render_contract_args,
        run_check=_run,
        help_tokens=_HELP_TOKENS,
    )
