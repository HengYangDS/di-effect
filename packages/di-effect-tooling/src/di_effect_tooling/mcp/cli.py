"""Unified MCP CLI (install, smoke, render, paths).

Responsibility: Provide CLI entry points for MCP setup and diagnostics.
Usage: Invoke via `python -m di_effect_tooling.mcp <command>`.
Boundary: Orchestrates CLI flows; delegates to di_effect_tooling.mcp.runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib  # noqa: F401
import json
import os
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.mcp_report_sections import mcp_assembly_report_sections
from di_effect_tooling.cli.mcp_report_sections import mcp_doctor_report_sections
from di_effect_tooling.cli.mcp_report_sections import mcp_gate_report_sections
from di_effect_tooling.cli.mcp_report_sections import mcp_paths_report_sections
from di_effect_tooling.cli.mcp_report_sections import mcp_profile_report_sections
from di_effect_tooling.cli.mcp_reporting import mcp_clients_report_sections
from di_effect_tooling.cli.mcp_reporting import repo_local_ai_config_path
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report  # noqa: F401
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp._mcp_cli_internal import _append_gate_event
from di_effect_tooling.mcp._mcp_cli_internal import _append_mcp_event
from di_effect_tooling.mcp._mcp_cli_internal import _assert_memory_db_path_hygiene
from di_effect_tooling.mcp._mcp_cli_internal import _assert_no_unresolved_template_vars
from di_effect_tooling.mcp._mcp_cli_internal import _build_doctor_host_launcher_policy_payload
from di_effect_tooling.mcp._mcp_cli_internal import _build_target_drift_detail  # noqa: F401
from di_effect_tooling.mcp._mcp_cli_internal import _canonical_shared_profile
from di_effect_tooling.mcp._mcp_cli_internal import _collect_doctor_required_executables
from di_effect_tooling.mcp._mcp_cli_internal import _collect_managed_server_names
from di_effect_tooling.mcp._mcp_cli_internal import _collect_memory_db_path_hygiene_issues
from di_effect_tooling.mcp._mcp_cli_internal import _collect_required_managed_servers
from di_effect_tooling.mcp._mcp_cli_internal import _diagnose_mcp_config_path
from di_effect_tooling.mcp._mcp_cli_internal import _doctor_executable_check_name
from di_effect_tooling.mcp._mcp_cli_internal import _doctor_requires_youtrack_runtime
from di_effect_tooling.mcp._mcp_cli_internal import _emit_mcp_report
from di_effect_tooling.mcp._mcp_cli_internal import _load_mcp_assembly_or_exit
from di_effect_tooling.mcp._mcp_cli_internal import _load_template_and_shared_overlay
from di_effect_tooling.mcp._mcp_cli_internal import _mcp_available
from di_effect_tooling.mcp._mcp_cli_internal import _merge_template_with_shared
from di_effect_tooling.mcp._mcp_cli_internal import _parse_csv
from di_effect_tooling.mcp._mcp_cli_internal import _require_mcp_servers_map
from di_effect_tooling.mcp._mcp_cli_internal import _resolve_client_mcp_target
from di_effect_tooling.mcp._mcp_cli_internal import _resolve_gate_event_path
from di_effect_tooling.mcp._mcp_cli_internal import _resolve_gate_invalid_servers
from di_effect_tooling.mcp._mcp_cli_internal import _resolve_gate_required_servers
from di_effect_tooling.mcp._mcp_cli_internal import _resolve_install_client_configs
from di_effect_tooling.mcp._mcp_cli_internal import _resolve_pycharm_servers  # noqa: F401
from di_effect_tooling.mcp._mcp_cli_internal import _resolve_shared_overlay
from di_effect_tooling.mcp._mcp_cli_internal import _resolve_smoke_config_source
from di_effect_tooling.mcp._mcp_cli_internal import _run_smoke_subprocess
from di_effect_tooling.mcp._mcp_cli_internal import _update_install_pycharm
from di_effect_tooling.mcp._mcp_cli_internal import _validate_install_payloads
from di_effect_tooling.mcp._mcp_cli_internal import _write_install_client_configs
from di_effect_tooling.mcp.runtime.assembly import McpAssembly
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly  # noqa: F401
from di_effect_tooling.mcp.runtime.bootstrap import apply_repo_pythonpath
from di_effect_tooling.mcp.runtime.bootstrap import build_pythonpath  # noqa: F401
from di_effect_tooling.mcp.runtime.bootstrap import resolve_repo_root
from di_effect_tooling.mcp.runtime.clients import available_client_names
from di_effect_tooling.mcp.runtime.clients import default_ai_path
from di_effect_tooling.mcp.runtime.clients import default_junie_path
from di_effect_tooling.mcp.runtime.clients import resolve_clients
from di_effect_tooling.mcp.runtime.config import normalize_mcp_payload_for_host
from di_effect_tooling.mcp.runtime.config import render_template_text
from di_effect_tooling.mcp.runtime.config import write_json
from di_effect_tooling.mcp.runtime.pkgdata_access import read_mcp_pkgdata_text
from di_effect_tooling.mcp.runtime.pycharm import resolve_pycharm_root
from di_effect_tooling.mcp.runtime.pycharm import update_pycharm_servers  # noqa: F401
from di_effect_tooling.mcp.runtime.smoke import resolve_config
from di_effect_tooling.mcp.runtime.smoke import run_smoke_sync
from di_effect_tooling.mcp.runtime.spec import load_mcp_runtime_spec
from di_effect_tooling.mcp.runtime.templates import load_template_text
from di_effect_tooling.mcp.runtime.venv import resolve_mcp_python
from di_effect_tooling.mcp.runtime.work_provider_probe import (
    render_work_provider_runtime_probe_summary,
)
from di_effect_tooling.mcp.runtime.work_provider_probe import resolve_work_provider_runtime_probe
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'install',
    'smoke',
    'render',
    'doctor',
    'gate',
    'explain_profile',
    'validate_assembly',
    'paths',
    'list_clients',
    'main',
]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage di-effect MCP configs.', add_completion=False)
_PROFILE_HELP = (
    'Shared overlay profile name (use `explain-profile` or `validate-assembly --json` '
    'to inspect available profiles).'
)
_PYCHARM_ROOT_HELP = (
    'PyCharm config root override. Defaults to PYCHARM_CONFIG_ROOT, or selects the latest '
    'installed PyCharm config under JETBRAINS_CONFIG_HOME or the host-standard JetBrains '
    'config directory. If no installed config exists, set PYCHARM_VERSION to pin a specific '
    'version or pass --pycharm-config-root explicitly.'
)
_GATE_STAGE_PLAN = 'plan'
_GATE_STAGE_EDIT = 'edit'
_GATE_STAGE_VALIDATE = 'validate'
_GATE_STAGE_RELEASE = 'release'


@app.command()
def install(  # noqa: PLR0913
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root (defaults to auto-detected).',
    ),
    python_cmd: str = typer.Option(
        sys.executable,
        '--python',
        help='Python interpreter to use when creating the MCP venv.',
    ),
    mcp_python: Optional[str] = typer.Option(
        None,
        '--mcp-python',
        help='Explicit MCP python interpreter.',
    ),
    clients: Optional[str] = typer.Option(
        None,
        '--clients',
        help='Comma-separated client list (ai,junie). Defaults to all.',
    ),
    pycharm_config_root: Optional[str] = typer.Option(
        None,
        '--pycharm-config-root',
        help=_PYCHARM_ROOT_HELP,
    ),
    pycharm_servers: Optional[str] = typer.Option(
        None,
        '--pycharm-servers',
        help='Comma-separated server names to enable or "all".',
    ),
    junie_config: Optional[str] = typer.Option(
        None,
        '--junie-config',
        help='Junie MCP config path override.',
    ),
    ai_config: Optional[str] = typer.Option(
        None,
        '--ai-config',
        help='AI Assistant MCP config path override.',
    ),
    shared_config: Optional[str] = typer.Option(
        None,
        '--shared-config',
        help='Shared MCP config overlay path.',
    ),
    profile: Optional[str] = typer.Option(
        None,
        '--profile',
        help=_PROFILE_HELP,
    ),
    skip_shared: bool = typer.Option(
        False,
        '--skip-shared',
        help='Skip merging shared MCP config overlay.',
    ),
    skip_venv: bool = typer.Option(
        False,
        '--skip-venv',
        help='Skip creating the MCP venv.',
    ),
    skip_pycharm: bool = typer.Option(
        False,
        '--skip-pycharm',
        help='Skip updating PyCharm MCP settings.',
    ),
    skip_ai: bool = typer.Option(
        False,
        '--skip-ai',
        help='Skip updating the AI Assistant MCP config.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Install MCP configs and supporting files.

    Args:
        ctx (typer.Context): Typer context.
        repo_root_path (Optional[str]): Repository root override.
        python_cmd (str): Python interpreter for MCP venv creation.
        mcp_python (Optional[str]): Explicit MCP python interpreter.
        clients (Optional[str]): Comma-separated client list (ai,junie).
        pycharm_config_root (Optional[str]): PyCharm config root override.
        pycharm_servers (Optional[str]): Comma-separated server names or "all".
        junie_config (Optional[str]): Junie MCP config path override.
        ai_config (Optional[str]): AI Assistant MCP config path override.
        shared_config (Optional[str]): Shared MCP config overlay path.
        profile (Optional[str]): Shared overlay profile.
        skip_shared (bool): Skip merging shared MCP config overlay.
        skip_venv (bool): Skip creating the MCP venv.
        skip_pycharm (bool): Skip updating PyCharm MCP settings.
        skip_ai (bool): Skip updating the AI Assistant MCP config.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section path.
        log_json (bool): Emit JSON logs.

    Returns:
        int: Exit code.
    """
    args = prepare_cli_args(
        ctx,
        repo_root_path=repo_root_path,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        clients=clients,
        pycharm_config_root=pycharm_config_root,
        pycharm_servers=pycharm_servers,
        junie_config=junie_config,
        ai_config=ai_config,
        shared_config=shared_config,
        profile=profile,
        skip_shared=skip_shared,
        skip_venv=skip_venv,
        skip_pycharm=skip_pycharm,
        skip_ai=skip_ai,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    root = resolve_repo_root(args.repo_root_path)
    assembly = _load_mcp_assembly_or_exit(root=root)
    runtime_spec = load_mcp_runtime_spec(root=root)
    root_str = str(root)
    resolved_python = resolve_mcp_python(
        root_str,
        args.mcp_python,
        args.python_cmd,
        not args.skip_venv,
        spec=runtime_spec,
    )
    template, shared = _load_template_and_shared_overlay(
        repo_root=root_str,
        mcp_python=resolved_python,
        shared_config=args.shared_config,
        skip_shared=args.skip_shared,
        profile=args.profile,
        assembly=assembly,
    )
    _validate_install_payloads(template, shared, root=root)
    managed_payload = _merge_template_with_shared(template=template, shared=shared)
    managed_server_names = _collect_managed_server_names(
        template=template,
        shared=shared,
        assembly=assembly,
    )
    client_configs = _resolve_install_client_configs(args)
    _write_install_client_configs(
        client_configs,
        managed_payload=managed_payload,
        managed_server_names=managed_server_names,
        runtime_spec=runtime_spec,
    )
    _update_install_pycharm(
        args=args,
        template=template,
        shared=shared,
        default_server_names=runtime_spec.default_server_names,
        assembly=assembly,
    )

    emit_line('MCP install complete.')
    return 0


@app.command()
def smoke(  # noqa: PLR0913
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root (defaults to auto-detected).',
    ),
    mcp_python: Optional[str] = typer.Option(
        None,
        '--mcp-python',
        help='Explicit MCP python interpreter.',
    ),
    python_cmd: str = typer.Option(
        sys.executable,
        '--python',
        help='Python interpreter to create MCP venv when needed.',
    ),
    ensure_venv_flag: bool = typer.Option(
        False,
        '--ensure-venv',
        help='Create MCP venv when missing.',
    ),
    timeout: Optional[int] = typer.Option(
        None,
        '--timeout',
        help='Timeout per server (seconds).',
    ),
    servers: Optional[str] = typer.Option(
        None,
        '--servers',
        help='Comma-separated server names to test (default: all in config).',
    ),
    mcp_config: Optional[str] = typer.Option(
        None,
        '--mcp-config',
        help='Path to an existing MCP config to validate (overrides template).',
    ),
    use_ai_config: bool = typer.Option(
        False,
        '--use-ai-config',
        help='Load the default user-level AI Assistant MCP config.',
    ),
    use_junie_config: bool = typer.Option(
        False,
        '--use-junie-config',
        help='Load the default user-level Junie MCP config.',
    ),
    use_repo_local_ai_config: bool = typer.Option(
        False,
        '--use-repo-local-ai-config',
        help='Load the repo-local AI MCP config for the active checkout.',
    ),
    write_event: bool = typer.Option(
        True,
        '--event-log/--no-event-log',
        help='Append smoke check events to var/tools/mcp/events.jsonl.',
    ),
    event_log_path: Optional[str] = typer.Option(
        None,
        '--event-log-path',
        help='Smoke event log path override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run MCP smoke tests against configured servers.

    Args:
        ctx (typer.Context): Typer context.
        repo_root_path (Optional[str]): Repository root override.
        mcp_python (Optional[str]): Explicit MCP python interpreter.
        python_cmd (str): Python interpreter for MCP venv creation.
        ensure_venv_flag (bool): Create MCP venv when missing.
        timeout (Optional[int]): Timeout per server (seconds).
        servers (Optional[str]): Comma-separated server names to test.
        mcp_config (Optional[str]): MCP config path override.
        use_ai_config (bool): Use default AI Assistant MCP config.
        use_junie_config (bool): Use default Junie MCP config.
        use_repo_local_ai_config (bool): Use repo-local AI MCP config for the active checkout.
        write_event (bool): Whether to append smoke events to JSONL.
        event_log_path (Optional[str]): Optional event log path override.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section path.
        log_json (bool): Emit JSON logs.

    Returns:
        int: Exit code.

    Raises:
        SystemExit: If arguments are invalid or MCP dependencies are missing.
    """
    args = prepare_cli_args(
        ctx,
        repo_root_path=repo_root_path,
        mcp_python=mcp_python,
        python_cmd=python_cmd,
        ensure_venv_flag=ensure_venv_flag,
        timeout=timeout,
        servers=servers,
        mcp_config=mcp_config,
        use_ai_config=use_ai_config,
        use_junie_config=use_junie_config,
        use_repo_local_ai_config=use_repo_local_ai_config,
        write_event=write_event,
        event_log_path=event_log_path,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    selected_configs = [
        flag
        for flag in (
            bool(args.use_ai_config),
            bool(args.use_junie_config),
            bool(args.use_repo_local_ai_config),
        )
        if flag
    ]
    if len(selected_configs) > 1:
        raise SystemExit(
            'Choose only one of --use-ai-config, --use-junie-config, or --use-repo-local-ai-config.'
        )

    repo_root = resolve_repo_root(args.repo_root_path)
    runtime_spec = load_mcp_runtime_spec(root=repo_root)
    if args.timeout is None:
        args.timeout = runtime_spec.default_timeout

    config_path = args.mcp_config
    if args.use_ai_config:
        config_path = default_ai_path()
    elif args.use_junie_config:
        config_path = default_junie_path()
    elif args.use_repo_local_ai_config:
        config_path = repo_local_ai_config_path(repo_root)

    config, resolved_root, resolved_python = resolve_config(
        repo_root_path=str(repo_root),
        mcp_python=args.mcp_python,
        python_cmd=args.python_cmd,
        ensure_venv_flag=args.ensure_venv_flag,
        config_path=config_path,
        spec=runtime_spec,
    )
    _assert_memory_db_path_hygiene(
        config,
        root=Path(resolved_root),
        source='smoke config',
    )
    if not _mcp_available():
        if resolved_python == sys.executable and args.ensure_venv_flag:
            resolved_python = resolve_mcp_python(
                resolved_root,
                args.mcp_python,
                args.python_cmd,
                ensure_venv_flag=True,
            )
        if resolved_python == sys.executable:
            raise SystemExit('Missing dependency: install "mcp" to run MCP smoke tests.')
        return _run_smoke_subprocess(args, resolved_python, resolved_root)
    server_names = _parse_csv(args.servers)
    results = run_smoke_sync(
        config,
        resolved_root,
        args.timeout,
        server_names,
        spec=runtime_spec,
    )
    failed_servers = [
        str(item.get('name', '')) for item in results if not bool(item.get('ok', False))
    ]
    if args.write_event:
        resolved_event_path = _resolve_gate_event_path(Path(resolved_root), args.event_log_path)
        summary = [
            {
                'name': str(item.get('name', '')),
                'ok': bool(item.get('ok', False)),
                'tool_error': bool(item.get('tool_error', False)),
                'error': str(item.get('error', '')) if item.get('error') else '',
            }
            for item in results
        ]
        _append_mcp_event(
            resolved_event_path,
            event='mcp_smoke',
            payload={
                'ok': not failed_servers,
                'config_source': _resolve_smoke_config_source(args, config_path),
                'repo_root': str(resolved_root),
                'timeout': int(args.timeout),
                'server_count': len(summary),
                'servers': [item['name'] for item in summary],
                'failed_servers': failed_servers,
                'results': summary,
            },
        )
    emit_line(json.dumps(results, indent=2), flush=True)
    return 0 if not failed_servers else 1


@app.command()
def render(  # noqa: PLR0913
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root (defaults to auto-detected).',
    ),
    python_cmd: str = typer.Option(
        sys.executable,
        '--python',
        help='Python interpreter to resolve MCP python when needed.',
    ),
    mcp_python: Optional[str] = typer.Option(
        None,
        '--mcp-python',
        help='Explicit MCP python interpreter.',
    ),
    ensure_venv_flag: bool = typer.Option(
        False,
        '--ensure-venv',
        help='Create MCP venv when missing.',
    ),
    shared_config: Optional[str] = typer.Option(
        None,
        '--shared-config',
        help='Shared MCP config overlay path.',
    ),
    profile: Optional[str] = typer.Option(
        None,
        '--profile',
        help=_PROFILE_HELP,
    ),
    skip_shared: bool = typer.Option(
        False,
        '--skip-shared',
        help='Skip merging shared MCP config overlay.',
    ),
    output_path: Optional[str] = typer.Option(
        None,
        '--output',
        help='Write the rendered config to this path instead of stdout.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Render MCP config to stdout or a file.

    Args:
        ctx (typer.Context): Typer context.
        repo_root_path (Optional[str]): Repository root override.
        python_cmd (str): Python interpreter for MCP venv creation.
        mcp_python (Optional[str]): Explicit MCP python interpreter.
        ensure_venv_flag (bool): Create MCP venv when missing.
        shared_config (Optional[str]): Shared MCP config overlay path.
        profile (Optional[str]): Shared overlay profile.
        skip_shared (bool): Skip merging shared MCP config overlay.
        output_path (Optional[str]): Output file path.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section path.
        log_json (bool): Emit JSON logs.

    Returns:
        int: Exit code.
    """
    args = prepare_cli_args(
        ctx,
        repo_root_path=repo_root_path,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        shared_config=shared_config,
        profile=profile,
        skip_shared=skip_shared,
        output_path=output_path,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    root = resolve_repo_root(args.repo_root_path)
    assembly = _load_mcp_assembly_or_exit(root=root)
    root_str = str(root)
    resolved_python = resolve_mcp_python(
        root_str,
        args.mcp_python,
        args.python_cmd,
        args.ensure_venv_flag,
    )
    template, shared = _load_template_and_shared_overlay(
        repo_root=root_str,
        mcp_python=resolved_python,
        shared_config=args.shared_config,
        skip_shared=args.skip_shared,
        profile=args.profile,
        assembly=assembly,
    )
    merged = _merge_template_with_shared(template=template, shared=shared)

    if args.output_path:
        write_json(args.output_path, merged)
        emit_line('Rendered MCP config written to:', args.output_path)
        return 0

    emit_line(json.dumps(merged, indent=2), flush=True)
    return 0


@app.command()
def doctor(  # noqa: PLR0912, PLR0913, PLR0915, C901
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root (defaults to auto-detected).',
    ),
    python_cmd: str = typer.Option(
        sys.executable,
        '--python',
        help='Python interpreter to resolve MCP python when needed.',
    ),
    mcp_python: Optional[str] = typer.Option(
        None,
        '--mcp-python',
        help='Explicit MCP python interpreter.',
    ),
    ensure_venv_flag: bool = typer.Option(
        False,
        '--ensure-venv',
        help='Create MCP venv when missing.',
    ),
    clients: Optional[str] = typer.Option(
        None,
        '--clients',
        help='Comma-separated client list (ai,junie). Defaults to all.',
    ),
    skip_ai: bool = typer.Option(
        False,
        '--skip-ai',
        help='Skip validating the AI Assistant MCP config path.',
    ),
    shared_config: Optional[str] = typer.Option(
        None,
        '--shared-config',
        help='Shared MCP config overlay path.',
    ),
    profile: Optional[str] = typer.Option(
        None,
        '--profile',
        help=_PROFILE_HELP,
    ),
    skip_shared: bool = typer.Option(
        False,
        '--skip-shared',
        help='Skip validating shared MCP config overlay.',
    ),
    strict: bool = typer.Option(
        False,
        '--strict',
        help='Treat optional checks as required.',
    ),
    json_output: bool = typer.Option(
        False,
        '--json',
        help='Emit diagnostics as JSON.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run MCP environment preflight checks.

    Args:
        ctx (typer.Context): Typer command context.
        repo_root_path (Optional[str]): Repository root path override.
        python_cmd (str): Python command used for MCP interpreter resolution.
        mcp_python (Optional[str]): Explicit MCP Python executable.
        ensure_venv_flag (bool): Whether to create MCP venv when missing.
        clients (Optional[str]): Comma-separated MCP client keys to validate.
        skip_ai (bool): Whether to skip AI client validation.
        shared_config (Optional[str]): Shared overlay config path override.
        profile (Optional[str]): Shared overlay profile name.
        skip_shared (bool): Whether to skip shared overlay validation.
        strict (bool): Whether optional checks should fail doctor status.
        json_output (bool): Emit JSON output when true.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section name.
        log_json (bool): Enable JSON logging mode.

    Returns:
        int: Exit code.
    """
    args = prepare_cli_args(
        ctx,
        repo_root_path=repo_root_path,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        clients=clients,
        skip_ai=skip_ai,
        shared_config=shared_config,
        profile=profile,
        skip_shared=skip_shared,
        strict=strict,
        json_output=json_output,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    strict_mode = args.strict if isinstance(args.strict, bool) else False
    json_mode = args.json_output if isinstance(args.json_output, bool) else False

    checks: List[Dict[str, object]] = []
    managed_payload: Optional[Dict[str, object]] = None
    managed_launchers: List[str] = []
    optional_launchers: List[str] = []

    def _record(name: str, ok: bool, detail: str, *, required: bool = True) -> None:
        checks.append({'name': name, 'ok': ok, 'required': required, 'detail': detail})

    root = resolve_repo_root(args.repo_root_path)
    _record('repo_root', root.exists(), str(root))

    runtime_spec = load_mcp_runtime_spec(root=root)
    optional_launchers = list(runtime_spec.doctor_optional_executables)
    _record('runtime_spec', True, 'Loaded runtime spec.')

    try:
        resolved_python = resolve_mcp_python(
            str(root),
            args.mcp_python,
            args.python_cmd,
            args.ensure_venv_flag,
            spec=runtime_spec,
        )
        result = run_command([resolved_python, '--version'], capture_output=True)
        _record(
            'mcp_python',
            result.returncode == 0,
            (result.stdout or result.stderr or resolved_python).strip(),
        )
    except (OSError, RuntimeError, SystemExit, ValueError) as exc:
        _record('mcp_python', False, str(exc))
        resolved_python = args.mcp_python or args.python_cmd

    try:
        template_text = load_template_text()
        managed_template = render_template_text(template_text, str(root), resolved_python)
        _record('base_template', True, 'Base MCP template is available.')
    except (FileNotFoundError, TypeError, json.JSONDecodeError) as exc:
        _record('base_template', False, str(exc))
        managed_template = None

    try:
        assembly = _load_mcp_assembly_or_exit(root=root)
        shared_overlay = _resolve_shared_overlay(
            str(root),
            resolved_python,
            shared_config=args.shared_config,
            skip_shared=args.skip_shared,
            profile=args.profile,
            assembly=assembly,
        )
        _record('shared_overlay', True, 'Shared overlay resolved.')
    except SystemExit as exc:
        _record('shared_overlay', False, str(exc))
        shared_overlay = None
        assembly = None

    if managed_template is not None and assembly is not None:
        merged_payload = _merge_template_with_shared(
            template=managed_template, shared=shared_overlay
        )
        normalized_payload = normalize_mcp_payload_for_host(
            merged_payload,
            runtime_spec=runtime_spec,
        )
        managed_payload = normalized_payload or merged_payload

    try:
        client_configs = resolve_clients(
            args.clients,
            skip_ai=args.skip_ai,
            strict=True,
        )
    except ValueError as exc:
        _record('clients', False, str(exc))
        client_configs = []
    if not client_configs:
        names = ', '.join(available_client_names())
        _record('clients', False, f'No MCP clients selected. Available clients: {names}.')
    for client in client_configs:
        client_config_path = Path(client['config_path']).expanduser()
        config_parent = client_config_path.parent
        target_name = _resolve_client_mcp_target(client)
        _record(
            f'client_{client["key"]}',
            config_parent.exists(),
            f'{client["config_path"]} (parent: {config_parent})',
        )
        required_managed_servers = ()
        if managed_payload is not None:
            required_managed_servers = _collect_required_managed_servers(
                managed_payload,
                target=target_name,
                runtime_spec=runtime_spec,
            )
        config_ok, config_detail = _diagnose_mcp_config_path(
            client_config_path,
            target=target_name,
            runtime_spec=runtime_spec,
            required_managed_servers=required_managed_servers,
        )
        _record(
            f'client_{client["key"]}_config',
            config_ok,
            config_detail,
        )

    if managed_template is not None and assembly is not None:
        managed_launchers = sorted(
            _collect_doctor_required_executables(
                managed_payload,
                client_configs=client_configs,
                runtime_spec=runtime_spec,
                resolved_python=resolved_python,
            )
        )
        for executable in managed_launchers:
            path_value = find_executable(executable)
            _record(
                _doctor_executable_check_name(executable),
                path_value is not None,
                path_value or f'{executable} not found',
            )
    optional_launchers = [
        executable
        for executable in runtime_spec.doctor_optional_executables
        if executable not in managed_launchers
    ]
    for executable in optional_launchers:
        path_value = find_executable(executable)
        _record(
            _doctor_executable_check_name(executable),
            path_value is not None,
            path_value or f'{executable} not found',
            required=False,
        )

    repo_local_ai_config = (root / '.ai' / 'mcp' / 'mcp.json').resolve()
    repo_local_required_managed_servers = ()
    if managed_payload is not None:
        repo_local_required_managed_servers = _collect_required_managed_servers(
            managed_payload,
            target='repo-local-ai',
            runtime_spec=runtime_spec,
        )
    repo_local_ok, repo_local_detail = _diagnose_mcp_config_path(
        repo_local_ai_config,
        target='repo-local-ai',
        runtime_spec=runtime_spec,
        required_managed_servers=repo_local_required_managed_servers,
    )
    _record(
        'repo_local_ai_config',
        repo_local_ok,
        repo_local_detail,
        required=repo_local_ai_config.exists(),
    )
    if managed_payload is not None and _doctor_requires_youtrack_runtime(managed_payload):
        runtime_probe = resolve_work_provider_runtime_probe('youtrack')
        _record(
            'youtrack_runtime',
            bool(runtime_probe.get('runtime_ready', False)),
            render_work_provider_runtime_probe_summary(runtime_probe),
            required=bool(runtime_probe.get('runtime_check_required')),
        )

    if strict_mode:
        ok = all(bool(entry['ok']) for entry in checks)
    else:
        ok = all(bool(entry['ok']) or not bool(entry['required']) for entry in checks)
    payload = {
        'ok': ok,
        'strict': strict_mode,
        'repo_root': str(root),
        'checks': checks,
        'managed_launchers': managed_launchers,
        'optional_launchers': optional_launchers,
        'host_launcher_policy': _build_doctor_host_launcher_policy_payload(runtime_spec),
    }
    if json_mode:
        emit_line(json.dumps(payload, indent=2), flush=True)
    else:
        _emit_mcp_report(
            'MCP Doctor',
            report_type='mcp_doctor',
            sections=mcp_doctor_report_sections(payload),
        )
    return 0 if ok else 1


@app.command()
def gate(  # noqa: PLR0913
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root (defaults to auto-detected).',
    ),
    python_cmd: str = typer.Option(
        sys.executable,
        '--python',
        help='Python interpreter to resolve MCP python when needed.',
    ),
    mcp_python: Optional[str] = typer.Option(
        None,
        '--mcp-python',
        help='Explicit MCP python interpreter.',
    ),
    ensure_venv_flag: bool = typer.Option(
        False,
        '--ensure-venv',
        help='Create MCP venv when missing.',
    ),
    shared_config: Optional[str] = typer.Option(
        None,
        '--shared-config',
        help='Shared MCP config overlay path.',
    ),
    profile: Optional[str] = typer.Option(
        None,
        '--profile',
        help=_PROFILE_HELP,
    ),
    skip_shared: bool = typer.Option(
        False,
        '--skip-shared',
        help='Skip merging shared MCP config overlay.',
    ),
    stage: str = typer.Option(
        _GATE_STAGE_VALIDATE,
        '--stage',
        help='Agent stage gate: plan, edit, validate, or release.',
    ),
    require_servers: Optional[str] = typer.Option(
        None,
        '--require-servers',
        help='Extra comma-separated server names required by this gate.',
    ),
    strict: bool = typer.Option(
        False,
        '--strict',
        help='Require each required server to define a valid command or URL.',
    ),
    write_event: bool = typer.Option(
        True,
        '--event-log/--no-event-log',
        help='Append gate check events to var/tools/mcp/events.jsonl.',
    ),
    event_log_path: Optional[str] = typer.Option(
        None,
        '--event-log-path',
        help='Gate event log path override.',
    ),
    json_output: bool = typer.Option(
        False,
        '--json',
        help='Emit gate diagnostics as JSON.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate MCP stage requirements and optionally persist gate events.

    Args:
        ctx (typer.Context): Typer command context.
        repo_root_path (Optional[str]): Repository root path override.
        python_cmd (str): Python command used for MCP interpreter resolution.
        mcp_python (Optional[str]): Explicit MCP Python executable.
        ensure_venv_flag (bool): Whether to create MCP venv when missing.
        shared_config (Optional[str]): Shared overlay config path override.
        profile (Optional[str]): Shared overlay profile.
        skip_shared (bool): Whether to skip shared overlay merge.
        stage (str): Agent stage gate value.
        require_servers (Optional[str]): Extra required server names.
        strict (bool): Whether to require command/url endpoints for required servers.
        write_event (bool): Whether to append gate events to JSONL.
        event_log_path (Optional[str]): Optional event log path override.
        json_output (bool): Emit JSON output when true.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section name.
        log_json (bool): Enable JSON logging mode.

    Returns:
        int: Exit code.
    """
    args = prepare_cli_args(
        ctx,
        repo_root_path=repo_root_path,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        shared_config=shared_config,
        profile=profile,
        skip_shared=skip_shared,
        stage=stage,
        require_servers=require_servers,
        strict=strict,
        write_event=write_event,
        event_log_path=event_log_path,
        json_output=json_output,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    root = resolve_repo_root(args.repo_root_path)
    assembly = _load_mcp_assembly_or_exit(root=root)
    stage_name = _normalize_gate_stage(args.stage, assembly=assembly)
    root_str = str(root)
    resolved_python = resolve_mcp_python(
        root_str,
        args.mcp_python,
        args.python_cmd,
        args.ensure_venv_flag,
    )
    template, shared = _load_template_and_shared_overlay(
        repo_root=root_str,
        mcp_python=resolved_python,
        shared_config=args.shared_config,
        skip_shared=args.skip_shared,
        profile=args.profile,
        assembly=assembly,
    )
    merged = _merge_template_with_shared(template=template, shared=shared)
    _assert_no_unresolved_template_vars(merged, source='gate payload')
    memory_db_issues = _collect_memory_db_path_hygiene_issues(merged, root=root)

    canonical_profile = _canonical_shared_profile(args.profile, assembly=assembly)
    required_servers = _resolve_gate_required_servers(
        canonical_profile,
        stage_name,
        args.require_servers,
        assembly=assembly,
    )
    mcp_servers = _require_mcp_servers_map(merged, source='gate payload')
    available_servers = sorted(mcp_servers.keys())
    missing_servers = [name for name in required_servers if name not in mcp_servers]
    invalid_servers = (
        _resolve_gate_invalid_servers(required_servers, mcp_servers) if args.strict else []
    )
    ok = not missing_servers and not invalid_servers and not memory_db_issues
    payload = {
        'ok': ok,
        'profile': canonical_profile,
        'stage': stage_name,
        'strict': bool(args.strict),
        'required_servers': required_servers,
        'available_servers': available_servers,
        'missing_servers': missing_servers,
        'invalid_servers': invalid_servers,
        'memory_db_issues': memory_db_issues,
    }
    if args.write_event:
        resolved_event_path = _resolve_gate_event_path(root, args.event_log_path)
        _append_gate_event(resolved_event_path, payload)
        payload['event_path'] = str(resolved_event_path)

    if args.json_output:
        emit_line(json.dumps(payload, indent=2), flush=True)
    else:
        _emit_mcp_report(
            'MCP Gate',
            report_type='mcp_gate',
            sections=mcp_gate_report_sections(payload),
        )
    return 0 if ok else 1


@app.command('explain-profile')
def explain_profile(
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root (defaults to auto-detected).',
    ),
    profile: Optional[str] = typer.Option(
        None,
        '--profile',
        help=_PROFILE_HELP,
    ),
    json_output: bool = typer.Option(
        False,
        '--json',
        help='Emit profile explanation as JSON.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Explain MCP profile composition from assembly config.

    Args:
        ctx (typer.Context): Input ctx.
        repo_root_path (Optional[str]): Input repo root path.
        profile (Optional[str]): Input profile.
        json_output (bool): Input json output.
        config_path (Optional[str]): Input config path.
        config_section (Optional[str]): Input config section.
        log_json (bool): Input log json.

    Returns:
        int: Computed result.

    Raises:
        SystemExit: Raised when the operation fails.
    """
    args = prepare_cli_args(
        ctx,
        repo_root_path=repo_root_path,
        profile=profile,
        json_output=json_output,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = resolve_repo_root(args.repo_root_path)
    assembly = _load_mcp_assembly_or_exit(root=root)
    try:
        payload = assembly.explain_profile(args.profile)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc

    if args.json_output:
        emit_line(json.dumps(payload, indent=2), flush=True)
        return 0

    _emit_mcp_report(
        'MCP Profile',
        report_type='mcp_profile',
        sections=mcp_profile_report_sections(payload),
    )
    return 0


@app.command('validate-assembly')
def validate_assembly(  # noqa: C901
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root (defaults to auto-detected).',
    ),
    profile: Optional[str] = typer.Option(
        None,
        '--profile',
        help='Optional profile to validate (default: validate all canonical profiles).',
    ),
    check_env: bool = typer.Option(
        False,
        '--check-env',
        help='Validate required environment variables for selected profile(s).',
    ),
    json_output: bool = typer.Option(
        False,
        '--json',
        help='Emit assembly diagnostics as JSON.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate MCP assembly schema and profile resolution integrity.

    Args:
        ctx (typer.Context): Input ctx.
        repo_root_path (Optional[str]): Input repo root path.
        profile (Optional[str]): Input profile.
        check_env (bool): Input check env.
        json_output (bool): Input json output.
        config_path (Optional[str]): Input config path.
        config_section (Optional[str]): Input config section.
        log_json (bool): Input log json.

    Returns:
        int: Computed result.

    Raises:
        SystemExit: Raised when the operation fails.
    """
    args = prepare_cli_args(
        ctx,
        repo_root_path=repo_root_path,
        profile=profile,
        check_env=check_env,
        json_output=json_output,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = resolve_repo_root(args.repo_root_path)
    assembly = _load_mcp_assembly_or_exit(root=root)
    issues: List[str] = []
    missing_env: Dict[str, List[str]] = {}

    for component_name, component in sorted(assembly.components.items()):
        try:
            read_mcp_pkgdata_text(
                str(component['resource']),
                required=True,
                missing_prefix='Missing MCP template resource',
            )
        except FileNotFoundError as exc:
            issues.append(f'{component_name}: {exc}')

    if args.profile:
        try:
            selected_profiles = [assembly.canonical_profile(args.profile)]
        except ConfigError as exc:
            raise SystemExit(str(exc)) from exc
    else:
        selected_profiles = list(assembly.profiles.keys())

    if args.check_env:
        for profile_name in selected_profiles:
            missing = []
            for env_name in assembly.profile_required_env(profile_name):
                raw = os.environ.get(env_name)
                if raw is None or not raw.strip():
                    missing.append(env_name)
            if missing:
                missing_env[profile_name] = sorted(missing)

    profile_diagnostics: Dict[str, Dict[str, object]] = {}
    for profile_name in selected_profiles:
        explanation = assembly.explain_profile(profile_name)
        profile_diagnostics[profile_name] = {
            'inheritance_chain': explanation['inheritance_chain'],
            'provider_selection_trace': explanation['provider_selection_trace'],
            'required_env': explanation['required_env'],
            'gate_trace_by_stage': explanation['gate_trace_by_stage'],
        }

    ok = not issues and not missing_env
    payload = {
        'ok': ok,
        'repo_root': str(root),
        'schema_version': assembly.schema_version,
        'default_profile': assembly.default_profile,
        'capabilities': list(assembly.capability_order),
        'gate_stages': list(assembly.gate_stages),
        'canonical_profiles': list(assembly.profiles.keys()),
        'aliases': dict(assembly.aliases),
        'contract_profiles': list(assembly.contract_profiles),
        'selected_profiles': selected_profiles,
        'profile_diagnostics': profile_diagnostics,
        'issues': issues,
        'missing_env': missing_env,
    }

    if args.json_output:
        emit_line(json.dumps(payload, indent=2), flush=True)
    else:
        _emit_mcp_report(
            'MCP Assembly',
            report_type='mcp_assembly',
            sections=mcp_assembly_report_sections(payload),
        )
    return 0 if ok else 1


@app.command()
def paths(
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root override.',
    ),
    pycharm_config_root: Optional[str] = typer.Option(
        None,
        '--pycharm-config-root',
        help=_PYCHARM_ROOT_HELP,
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Show resolved MCP-related paths.

    Args:
        ctx (typer.Context): Typer context.
        repo_root_path (Optional[str]): Repository root override.
        pycharm_config_root (Optional[str]): PyCharm config root override.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section path.
        log_json (bool): Emit JSON logs.

    Returns:
        int: Exit code.

    Raises:
        SystemExit: Raised when the operation fails.
    """
    args = prepare_cli_args(
        ctx,
        repo_root_path=repo_root_path,
        pycharm_config_root=pycharm_config_root,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    root = resolve_repo_root(args.repo_root_path)
    try:
        pycharm_root = resolve_pycharm_root(args.pycharm_config_root)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    _emit_mcp_report(
        'MCP Paths',
        report_type='mcp_paths',
        sections=mcp_paths_report_sections(
            root=root,
            pycharm_root=pycharm_root,
            junie_config_path=default_junie_path(),
            ai_config_path=default_ai_path(),
        ),
    )
    return 0


@app.command('list')
def list_clients(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """List MCP client config paths.

    Args:
        ctx (typer.Context): Typer context.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section path.
        log_json (bool): Emit JSON logs.

    Returns:
        int: Exit code.
    """
    prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = resolve_repo_root(None)
    clients = resolve_clients(None)
    _emit_mcp_report(
        'MCP Clients',
        report_type='mcp_clients',
        sections=mcp_clients_report_sections(
            clients,
            repo_local_ai_config=repo_local_ai_config_path(root),
        ),
    )
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _normalize_gate_stage(stage: str, *, assembly: McpAssembly) -> str:
    """Normalize and validate MCP gate stage values.

    Args:
        stage (str): Raw gate stage value.
        assembly (McpAssembly): Loaded MCP assembly config.

    Returns:
        str: Normalized gate stage.

    Raises:
        SystemExit: If stage is not recognized.
    """
    normalized_stage = (stage or _GATE_STAGE_VALIDATE).strip().lower()
    if normalized_stage not in assembly.gate_stages:
        allowed = ', '.join(assembly.gate_stages)
        raise SystemExit(f'Unknown MCP gate stage: {stage}. Allowed: {allowed}.')
    return normalized_stage


def _run_cli(argv: Optional[List[str]] = None, *, prog_name: Optional[str] = None) -> int:
    """Run the MCP CLI with optional argv override.

    Args:
        argv (Optional[List[str]]): Optional argv override.
        prog_name (Optional[str]): Optional program name override.

    Returns:
        int: Exit code.
    """
    apply_repo_pythonpath(Path(__file__))
    if argv is not None:
        base = prog_name or sys.argv[0]
        sys.argv = [base, *list(argv)]
    return run_app(app)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: Exit code.
    """
    return _run_cli()


if __name__ == '__main__':
    raise SystemExit(main())
