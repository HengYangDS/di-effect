"""Unified MCP CLI (install, smoke, render, paths).

Responsibility: Provide CLI entry points for MCP setup and diagnostics.
Usage: Invoke via `python -m di_effect_tooling.mcp <command>`.
Boundary: Orchestrates CLI flows; delegates to di_effect_tooling.mcp.runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import json
import os
import sys
from copy import deepcopy
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.assembly import McpAssembly
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.mcp.runtime.bootstrap import apply_repo_pythonpath
from di_effect_tooling.mcp.runtime.clients import available_client_names
from di_effect_tooling.mcp.runtime.clients import default_ai_path
from di_effect_tooling.mcp.runtime.clients import default_junie_path
from di_effect_tooling.mcp.runtime.clients import resolve_clients
from di_effect_tooling.mcp.runtime.config import merge_mcp_config
from di_effect_tooling.mcp.runtime.config import normalize_mcp_payload_for_host
from di_effect_tooling.mcp.runtime.config import read_json
from di_effect_tooling.mcp.runtime.config import render_template
from di_effect_tooling.mcp.runtime.config import render_template_text
from di_effect_tooling.mcp.runtime.config import sanitize_mcp_payload_for_target
from di_effect_tooling.mcp.runtime.config import write_json
from di_effect_tooling.mcp.runtime.paths import build_repo_pythonpath
from di_effect_tooling.mcp.runtime.paths import resolve_repo_root
from di_effect_tooling.mcp.runtime.pkgdata_access import read_mcp_pkgdata_text
from di_effect_tooling.mcp.runtime.pycharm import resolve_pycharm_root
from di_effect_tooling.mcp.runtime.pycharm import update_pycharm_servers
from di_effect_tooling.mcp.runtime.smoke import resolve_config
from di_effect_tooling.mcp.runtime.smoke import run_smoke_sync
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.spec import load_mcp_runtime_spec
from di_effect_tooling.mcp.runtime.targets import LOCAL_CLIENT_TARGET
from di_effect_tooling.mcp.runtime.targets import load_mcp_target_rules
from di_effect_tooling.mcp.runtime.template_contract import MCP_TEMPLATE_STRICT_RENDER_KEYS
from di_effect_tooling.mcp.runtime.template_contract import collect_memory_db_path_hygiene_issues
from di_effect_tooling.mcp.runtime.template_contract import collect_unresolved_template_vars
from di_effect_tooling.mcp.runtime.templates import load_template_text
from di_effect_tooling.mcp.runtime.venv import resolve_mcp_python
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
_REQUIRED_RESOLVED_TEMPLATE_VARS = MCP_TEMPLATE_STRICT_RENDER_KEYS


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
    args = SimpleNamespace(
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
    )
    apply_cli_options(
        ctx,
        args,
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
    args = SimpleNamespace(
        repo_root_path=repo_root_path,
        mcp_python=mcp_python,
        python_cmd=python_cmd,
        ensure_venv_flag=ensure_venv_flag,
        timeout=timeout,
        servers=servers,
        mcp_config=mcp_config,
        use_ai_config=use_ai_config,
        use_junie_config=use_junie_config,
        write_event=write_event,
        event_log_path=event_log_path,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    if args.use_ai_config and args.use_junie_config:
        raise SystemExit('Choose one of --use-ai-config or --use-junie-config.')

    runtime_spec = load_mcp_runtime_spec(root=resolve_repo_root(args.repo_root_path))
    if args.timeout is None:
        args.timeout = runtime_spec.default_timeout

    config_path = args.mcp_config
    if args.use_ai_config:
        config_path = default_ai_path()
    elif args.use_junie_config:
        config_path = default_junie_path()

    config, resolved_root, resolved_python = resolve_config(
        repo_root_path=args.repo_root_path,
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
        failed_servers = [item['name'] for item in summary if not bool(item['ok'])]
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
    return 0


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
    args = SimpleNamespace(
        repo_root_path=repo_root_path,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        shared_config=shared_config,
        profile=profile,
        skip_shared=skip_shared,
        output_path=output_path,
    )
    apply_cli_options(
        ctx,
        args,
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
def doctor(  # noqa: PLR0913, PLR0915, C901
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
    args = SimpleNamespace(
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
    )
    apply_cli_options(
        ctx,
        args,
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
        config_ok, config_detail = _diagnose_mcp_config_path(
            client_config_path,
            target=target_name,
            runtime_spec=runtime_spec,
        )
        _record(
            f'client_{client["key"]}_config',
            config_ok,
            config_detail,
        )

    if managed_template is not None and assembly is not None:
        merged_payload = _merge_template_with_shared(
            template=managed_template, shared=shared_overlay
        )
        normalized_payload = normalize_mcp_payload_for_host(
            merged_payload,
            runtime_spec=runtime_spec,
        )
        managed_payload = normalized_payload or merged_payload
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
    repo_local_ok, repo_local_detail = _diagnose_mcp_config_path(
        repo_local_ai_config,
        target='repo-local-ai',
        runtime_spec=runtime_spec,
    )
    _record(
        'repo_local_ai_config',
        repo_local_ok,
        repo_local_detail,
        required=repo_local_ai_config.exists(),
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
            sections=_mcp_doctor_report_sections(payload),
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
    args = SimpleNamespace(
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
    )
    apply_cli_options(
        ctx,
        args,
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
            sections=_mcp_gate_report_sections(payload),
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
    args = SimpleNamespace(
        repo_root_path=repo_root_path,
        profile=profile,
        json_output=json_output,
    )
    apply_cli_options(
        ctx,
        args,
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
        sections=_mcp_profile_report_sections(payload),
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
    args = SimpleNamespace(
        repo_root_path=repo_root_path,
        profile=profile,
        check_env=check_env,
        json_output=json_output,
    )
    apply_cli_options(
        ctx,
        args,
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
            sections=_mcp_assembly_report_sections(payload),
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
    args = SimpleNamespace(
        repo_root_path=repo_root_path,
        pycharm_config_root=pycharm_config_root,
    )
    apply_cli_options(
        ctx,
        args,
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
        sections=_mcp_paths_report_sections(root=root, pycharm_root=pycharm_root),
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
    args = SimpleNamespace()
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    clients = resolve_clients(None)
    _emit_mcp_report(
        'MCP Clients',
        report_type='mcp_clients',
        sections=_mcp_clients_report_sections(clients),
    )
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _status_label(ok: bool) -> str:
    """Return a stable human-facing status label.

    Args:
        ok (bool): Status flag.

    Returns:
        str: Human-facing status label.
    """
    return 'ok' if ok else 'failed'


def _emit_mcp_report(
    title: str,
    *,
    report_type: str,
    sections: List[Dict[str, object]],
    level: str = 'info',
) -> None:
    """Emit one structured MCP report.

    Args:
        title (str): Report title.
        report_type (str): Stable report type token.
        sections (List[Dict[str, object]]): Structured section payloads.
        level (str): Log level label.
    """
    emit_report(
        render_report_payload(title, sections),
        level=level,
        report_type=report_type,
        report_title=title,
        report_sections=sections,
    )


def _join_human_list(values: Iterable[str]) -> str:
    """Join display values for human-facing reports.

    Args:
        values (Iterable[str]): Values to join.

    Returns:
        str: Comma-separated display text.
    """
    items = [str(value).strip() for value in values if str(value).strip()]
    return ', '.join(items) if items else '(none)'


def _format_mcp_doctor_check(entry: Dict[str, object]) -> str:
    """Render one doctor check as a readable bullet item.

    Args:
        entry (Dict[str, object]): Doctor check entry.

    Returns:
        str: Human-facing bullet text.
    """
    name = str(entry.get('name') or '-').replace('_', ' ')
    status = 'ok' if bool(entry.get('ok')) else 'fail'
    requirement = 'required' if bool(entry.get('required')) else 'optional'
    detail = str(entry.get('detail') or '-')
    return '{0}: {1} ({2}) - {3}'.format(name, status, requirement, detail)


def _mcp_doctor_report_sections(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Build structured MCP doctor report sections.

    Args:
        payload (Dict[str, object]): Doctor payload.

    Returns:
        List[Dict[str, object]]: Structured section payloads.
    """
    checks = cast(List[Dict[str, object]], payload.get('checks') or [])
    managed_launchers = cast(List[str], payload.get('managed_launchers') or [])
    optional_launchers = cast(List[str], payload.get('optional_launchers') or [])
    host_launcher_policy = cast(Dict[str, object], payload.get('host_launcher_policy') or {})
    required_failures = 0
    optional_findings = 0
    for entry in checks:
        if bool(entry.get('ok')):
            continue
        if bool(entry.get('required')):
            required_failures += 1
        else:
            optional_findings += 1
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', _status_label(bool(payload.get('ok')))),
                ('Mode', 'strict' if bool(payload.get('strict')) else 'default'),
                ('Checks', len(checks)),
                ('Required failures', required_failures),
                ('Optional findings', optional_findings),
            ],
        )
    ]
    if managed_launchers or optional_launchers or host_launcher_policy:
        sections.append(
            section_payload(
                'Launchers',
                rows=[
                    ('Managed', _join_human_list(managed_launchers)),
                    ('Optional', _join_human_list(optional_launchers)),
                    (
                        'Windows wrapper suffix',
                        str(host_launcher_policy.get('windows_wrapper_suffix') or '-'),
                    ),
                ],
            )
        )
    if checks:
        sections.append(
            section_payload(
                'Checks',
                bullets=[_format_mcp_doctor_check(entry) for entry in checks],
            )
        )
    return sections


def _render_mcp_doctor_report(payload: Dict[str, object]) -> str:
    """Render a human-facing MCP doctor report from structured sections.

    Args:
        payload (Dict[str, object]): Doctor payload.

    Returns:
        str: Human-facing report text.
    """
    return render_report_payload('MCP Doctor', _mcp_doctor_report_sections(payload))


def _collect_doctor_required_executables(
    managed_payload: Dict[str, object],
    *,
    client_configs: Iterable[Dict[str, str]],
    runtime_spec: McpRuntimeSpec,
    resolved_python: str,
) -> Set[str]:
    """Collect required bare executables from managed payloads for doctor checks.

    Args:
        managed_payload (Dict[str, object]): Managed MCP payload under inspection.
        client_configs (Iterable[Dict[str, str]]): Client config payloads to validate.
        runtime_spec (McpRuntimeSpec): MCP runtime spec for host normalization.
        resolved_python (str): Resolved MCP Python executable token.

    Returns:
        Set[str]: Bare executables that doctor should verify on PATH.
    """
    executables: Set[str] = set()
    for payload in _iter_doctor_managed_payloads(
        managed_payload,
        client_configs=client_configs,
        runtime_spec=runtime_spec,
    ):
        executables.update(
            _collect_doctor_payload_executables(payload, resolved_python=resolved_python)
        )
    return executables


def _iter_doctor_managed_payloads(
    managed_payload: Dict[str, object],
    *,
    client_configs: Iterable[Dict[str, str]],
    runtime_spec: McpRuntimeSpec,
) -> Tuple[Dict[str, object], ...]:
    """Return distinct managed payload variants relevant to doctor validation.

    Args:
        managed_payload (Dict[str, object]): Base managed MCP payload.
        client_configs (Iterable[Dict[str, str]]): Client config payloads to inspect.
        runtime_spec (McpRuntimeSpec): MCP runtime spec for host normalization.

    Returns:
        Tuple[Dict[str, object], ...]: Distinct managed payload variants that doctor should inspect.
    """
    payloads: List[Dict[str, object]] = [managed_payload]
    seen_targets: Set[str] = set()
    for client in client_configs:
        target_name = _resolve_client_mcp_target(client)
        if target_name is None or target_name in seen_targets:
            continue
        seen_targets.add(target_name)
        sanitized = sanitize_mcp_payload_for_target(managed_payload, target=target_name)
        adapted = sanitized or managed_payload
        normalized = normalize_mcp_payload_for_host(adapted, runtime_spec=runtime_spec)
        payloads.append(normalized or adapted)
    if 'repo-local-ai' in seen_targets:
        return tuple(payloads)
    sanitized = sanitize_mcp_payload_for_target(managed_payload, target='repo-local-ai')
    adapted = sanitized or managed_payload
    normalized = normalize_mcp_payload_for_host(adapted, runtime_spec=runtime_spec)
    payloads.append(normalized or adapted)
    return tuple(payloads)


def _collect_doctor_payload_executables(
    payload: Dict[str, object],
    *,
    resolved_python: str,
) -> Set[str]:
    """Collect bare executable commands that doctor should resolve on PATH.

    Args:
        payload (Dict[str, object]): Managed MCP payload to inspect.
        resolved_python (str): Resolved MCP Python executable token.

    Returns:
        Set[str]: Bare executable names that should be discoverable on PATH.
    """
    executables: Set[str] = set()
    servers = _require_mcp_servers_map(payload, source='doctor managed payload')
    normalized_python = resolved_python.strip().lower()
    for server in servers.values():
        if not isinstance(server, dict):
            continue
        server_payload = cast(Dict[str, object], server)
        command = server_payload.get('command')
        executable = _normalize_doctor_executable(command, resolved_python=normalized_python)
        if executable is not None:
            executables.add(executable)
    return executables


def _normalize_doctor_executable(
    command: object,
    *,
    resolved_python: str,
) -> Optional[str]:
    """Return one PATH-resolved executable name for doctor checks, if applicable.

    Args:
        command (object): Raw launcher command candidate.
        resolved_python (str): Resolved MCP Python executable token.

    Returns:
        Optional[str]: Bare executable name to check, or ``None`` when no PATH lookup is needed.
    """
    if not isinstance(command, str):
        return None
    normalized = command.strip()
    if not normalized:
        return None
    if '/' in normalized or '\\' in normalized:
        return None
    if normalized.lower() == resolved_python:
        return None
    return normalized


def _doctor_executable_check_name(executable: str) -> str:
    """Return a stable doctor check name for one executable.

    Args:
        executable (str): Executable name reported by doctor.

    Returns:
        str: Stable check identifier for the executable.
    """
    token = ''.join(ch.lower() if ch.isalnum() else '_' for ch in executable).strip('_')
    return 'exe_{0}'.format(token or 'command')


def _build_doctor_host_launcher_policy_payload(
    runtime_spec: McpRuntimeSpec,
) -> Dict[str, object]:
    """Return host launcher policy details for doctor diagnostics.

    Args:
        runtime_spec (McpRuntimeSpec): MCP runtime spec providing host launcher policy rules.

    Returns:
        Dict[str, object]: Serializable host launcher policy details for diagnostics.
    """
    policy = runtime_spec.host_command_policy
    return {
        'wrapper_commands': list(policy.wrapper_commands),
        'windows_wrapper_suffix': policy.windows_wrapper_suffix,
        'windows_preserve_suffixes': list(policy.windows_preserve_suffixes),
        'posix_strip_suffixes': list(policy.posix_strip_suffixes),
    }


def _mcp_gate_report_sections(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Build structured MCP gate report sections.

    Args:
        payload (Dict[str, object]): Gate payload.

    Returns:
        List[Dict[str, object]]: Structured section payloads.
    """
    required_servers = cast(List[str], payload.get('required_servers') or [])
    available_servers = cast(List[str], payload.get('available_servers') or [])
    missing_servers = cast(List[str], payload.get('missing_servers') or [])
    invalid_servers = cast(List[str], payload.get('invalid_servers') or [])
    memory_db_issues = cast(List[str], payload.get('memory_db_issues') or [])
    summary_rows = [
        ('Status', _status_label(bool(payload.get('ok')))),
        ('Profile', str(payload.get('profile') or '-')),
        ('Stage', str(payload.get('stage') or '-')),
        ('Strict', bool(payload.get('strict'))),
        ('Required servers', len(required_servers)),
        ('Available servers', len(available_servers)),
    ]
    event_path = str(payload.get('event_path') or '').strip()
    if event_path:
        summary_rows.append(('Event log', event_path))
    sections = [section_payload('Summary', rows=summary_rows)]
    sections.append(
        section_payload(
            'Required Servers',
            bullets=required_servers or ['(none)'],
        )
    )
    if missing_servers:
        sections.append(section_payload('Missing Servers', bullets=missing_servers))
    if invalid_servers:
        sections.append(section_payload('Invalid Servers', bullets=invalid_servers))
    if memory_db_issues:
        sections.append(section_payload('Memory DB Hygiene', bullets=memory_db_issues))
    if available_servers:
        sections.append(
            section_payload(
                'Available Servers',
                body=[_join_human_list(available_servers)],
            )
        )
    return sections


def _render_mcp_gate_report(payload: Dict[str, object]) -> str:
    """Render a human-facing MCP gate report from structured sections.

    Args:
        payload (Dict[str, object]): Gate payload.

    Returns:
        str: Human-facing report text.
    """
    return render_report_payload('MCP Gate', _mcp_gate_report_sections(payload))


def _mcp_profile_report_sections(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Build structured MCP profile report sections.

    Args:
        payload (Dict[str, object]): Profile payload.

    Returns:
        List[Dict[str, object]]: Structured section payloads.
    """
    aliases = cast(List[str], payload.get('aliases') or [])
    provider_selection = cast(Dict[str, str], payload.get('provider_selection') or {})
    components = cast(List[Dict[str, object]], payload.get('components') or [])
    required_env = cast(List[str], payload.get('required_env') or [])
    gate_required_by_stage = cast(Dict[str, List[str]], payload.get('gate_required_by_stage') or {})
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Profile', str(payload.get('canonical_profile') or '-')),
                ('Aliases', _join_human_list(aliases)),
                ('Description', str(payload.get('description') or '(none)') or '(none)'),
            ],
        )
    ]
    if provider_selection:
        sections.append(
            section_payload(
                'Providers',
                rows=[
                    (capability_name, provider_name)
                    for capability_name, provider_name in provider_selection.items()
                ],
            )
        )
    if components:
        component_rows = []
        for component in components:
            component_servers = cast(List[str], component.get('servers') or [])
            component_name = str(component.get('name') or '-')
            component_resource = str(component.get('resource') or '-')
            component_rows.append(
                (
                    component_name,
                    '{0} -> {1}'.format(
                        component_resource,
                        _join_human_list(component_servers),
                    ),
                )
            )
        sections.append(section_payload('Components', rows=component_rows))
    sections.append(
        section_payload(
            'Environment',
            rows=[('Required env', _join_human_list(required_env))],
        )
    )
    if gate_required_by_stage:
        sections.append(
            section_payload(
                'Gate Requirements',
                rows=[
                    (stage_name, _join_human_list(names))
                    for stage_name, names in gate_required_by_stage.items()
                ],
            )
        )
    return sections


def _render_mcp_profile_report(payload: Dict[str, object]) -> str:
    """Render a human-facing MCP profile report from structured sections.

    Args:
        payload (Dict[str, object]): Profile payload.

    Returns:
        str: Human-facing report text.
    """
    return render_report_payload('MCP Profile', _mcp_profile_report_sections(payload))


def _mcp_assembly_report_sections(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Build structured MCP assembly report sections.

    Args:
        payload (Dict[str, object]): Assembly validation payload.

    Returns:
        List[Dict[str, object]]: Structured section payloads.
    """
    capabilities = cast(List[str], payload.get('capabilities') or [])
    gate_stages = cast(List[str], payload.get('gate_stages') or [])
    canonical_profiles = cast(List[str], payload.get('canonical_profiles') or [])
    contract_profiles = cast(List[str], payload.get('contract_profiles') or [])
    selected_profiles = cast(List[str], payload.get('selected_profiles') or [])
    aliases = cast(Dict[str, str], payload.get('aliases') or {})
    issues = cast(List[str], payload.get('issues') or [])
    missing_env = cast(Dict[str, List[str]], payload.get('missing_env') or {})
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', _status_label(bool(payload.get('ok')))),
                ('Schema version', payload.get('schema_version')),
                ('Default profile', str(payload.get('default_profile') or '-')),
                ('Profiles checked', len(selected_profiles)),
            ],
        ),
        section_payload(
            'Assembly',
            rows=[
                ('Selected profiles', _join_human_list(selected_profiles)),
                ('Capabilities', _join_human_list(capabilities)),
                ('Gate stages', _join_human_list(gate_stages)),
                ('Canonical profiles', _join_human_list(canonical_profiles)),
                ('Contract profiles', _join_human_list(contract_profiles)),
            ],
        ),
    ]
    if aliases:
        sections.append(
            section_payload(
                'Aliases',
                rows=[(key, value) for key, value in sorted(aliases.items())],
            )
        )
    if issues:
        sections.append(section_payload('Issues', bullets=issues))
    if missing_env:
        sections.append(
            section_payload(
                'Missing Environment',
                rows=[
                    (profile_name, _join_human_list(names))
                    for profile_name, names in sorted(missing_env.items())
                ],
            )
        )
    return sections


def _render_mcp_assembly_report(payload: Dict[str, object]) -> str:
    """Render a human-facing MCP assembly report from structured sections.

    Args:
        payload (Dict[str, object]): Assembly validation payload.

    Returns:
        str: Human-facing report text.
    """
    return render_report_payload('MCP Assembly', _mcp_assembly_report_sections(payload))


def _mcp_paths_report_sections(*, root: Path, pycharm_root: str) -> List[Dict[str, object]]:
    """Build structured MCP paths report sections.

    Args:
        root (Path): Repository root path.
        pycharm_root (str): Resolved PyCharm config root.

    Returns:
        List[Dict[str, object]]: Structured section payloads.
    """
    return [
        section_payload(
            'Summary',
            rows=[
                ('Repo root', str(root)),
                ('PyCharm root', pycharm_root),
                ('Junie config', default_junie_path()),
                ('AI config', default_ai_path()),
            ],
        )
    ]


def _mcp_clients_report_sections(clients: Iterable[Dict[str, str]]) -> List[Dict[str, object]]:
    """Build structured MCP clients report sections.

    Args:
        clients (Iterable[Dict[str, str]]): Resolved MCP client descriptors.

    Returns:
        List[Dict[str, object]]: Structured section payloads.
    """
    rows = [(str(client['label']), str(client['config_path'])) for client in clients]
    if rows:
        return [section_payload('Clients', rows=rows)]
    return [section_payload('Clients', body=['No clients resolved.'])]


def _resolve_install_client_configs(args: SimpleNamespace) -> List[Dict[str, str]]:
    """Resolve MCP client config targets for install.

    Args:
        args (SimpleNamespace): Parsed install arguments.

    Returns:
        List[Dict[str, str]]: Selected client config descriptors.

    Raises:
        SystemExit: If client selection is invalid or resolves to an empty set.
    """
    try:
        client_configs = resolve_clients(
            args.clients,
            skip_ai=args.skip_ai,
            overrides=_collect_install_client_overrides(args),
            strict=True,
        )
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if client_configs:
        return client_configs
    names = ', '.join(available_client_names())
    raise SystemExit(f'No MCP clients selected. Available clients: {names}.')


def _collect_install_client_overrides(args: SimpleNamespace) -> Dict[str, str]:
    """Collect install-time client config path overrides.

    Args:
        args (SimpleNamespace): Parsed install arguments.

    Returns:
        Dict[str, str]: Client-key to config-path override mapping.
    """
    overrides: Dict[str, str] = {}
    if args.junie_config:
        overrides['junie'] = args.junie_config
    if args.ai_config:
        overrides['ai'] = args.ai_config
    return overrides


def _write_install_client_configs(
    client_configs: Iterable[Dict[str, str]],
    *,
    managed_payload: Dict[str, object],
    managed_server_names: Set[str],
    runtime_spec: McpRuntimeSpec,
) -> None:
    """Write merged managed MCP payloads to the selected clients.

    Args:
        client_configs (Iterable[Dict[str, str]]): Selected client config descriptors.
        managed_payload (Dict[str, object]): Fully rendered managed MCP payload.
        managed_server_names (Set[str]): Server names owned by install flows.
        runtime_spec (McpRuntimeSpec): Runtime policy for host normalization.
    """
    for client in client_configs:
        existing_payload = read_json(client['config_path'])
        payload = _merge_managed_client_payload(
            existing=existing_payload,
            managed=managed_payload,
            managed_server_names=managed_server_names,
        )
        target_name = _resolve_client_mcp_target(client)
        if target_name is not None:
            sanitized = sanitize_mcp_payload_for_target(payload, target=target_name)
            if sanitized is not None:
                payload = sanitized
        normalized = normalize_mcp_payload_for_host(payload, runtime_spec=runtime_spec)
        if normalized is not None:
            payload = normalized
        write_json(client['config_path'], payload)
        emit_line('Updated MCP config:', client['config_path'])


def _update_install_pycharm(
    *,
    args: SimpleNamespace,
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
    default_server_names: Iterable[str],
    assembly: McpAssembly,
) -> None:
    """Update PyCharm MCP settings for install when enabled.

    Args:
        args (SimpleNamespace): Parsed install arguments.
        template (Dict[str, object]): Rendered base MCP payload.
        shared (Optional[Dict[str, object]]): Rendered shared overlay payload.
        default_server_names (Iterable[str]): Default PyCharm-enabled server names.
        assembly (McpAssembly): Loaded MCP assembly model.

    Raises:
        SystemExit: If PyCharm config root resolution fails.
    """
    if args.skip_pycharm:
        return
    pycharm_servers_value = args.pycharm_servers
    if _should_enable_all_pycharm_servers(
        value=pycharm_servers_value,
        shared=shared,
        shared_config=args.shared_config,
        profile=args.profile,
        assembly=assembly,
    ):
        pycharm_servers_value = 'all'
    server_names = _resolve_pycharm_servers(
        pycharm_servers_value,
        template,
        shared,
        default_server_names,
    )
    try:
        pycharm_root = resolve_pycharm_root(args.pycharm_config_root)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    xml_path = update_pycharm_servers(pycharm_root, server_names)
    emit_line('Updated PyCharm MCP config:', xml_path)


def _resolve_shared_overlay(
    repo_root: str,
    mcp_python: str,
    *,
    shared_config: Optional[str],
    skip_shared: bool,
    profile: Optional[str],
    assembly: Optional[McpAssembly] = None,
) -> Optional[Dict[str, object]]:
    """Resolve and render a shared MCP overlay from file or profile.

    Args:
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter path.
        shared_config (Optional[str]): Shared config file override.
        skip_shared (bool): Whether to skip shared overlays.
        profile (Optional[str]): Shared overlay profile.
        assembly (Optional[McpAssembly]): Optional preloaded assembly model.

    Returns:
        Optional[Dict[str, object]]: Rendered shared overlay payload.

    Raises:
        SystemExit: If profile is unknown, assembly config is invalid, or shared_config is missing.
    """
    if skip_shared:
        return None
    repo_root_path = Path(repo_root)
    model = assembly or _load_mcp_assembly_or_exit(root=repo_root_path)
    normalized_profile = _normalize_shared_profile(profile, assembly=model)
    try:
        model.canonical_profile(normalized_profile)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc
    if shared_config:
        overlay_path = Path(shared_config).expanduser().resolve()
        if not overlay_path.exists():
            raise SystemExit(f'Shared MCP config not found: {overlay_path}')
        return render_template(overlay_path, repo_root, mcp_python)
    canonical_profile = _canonical_shared_profile(normalized_profile, assembly=model)
    return _render_profile_overlay(canonical_profile, repo_root, mcp_python, assembly=model)


def _load_template_and_shared_overlay(
    *,
    repo_root: str,
    mcp_python: str,
    shared_config: Optional[str],
    skip_shared: bool,
    profile: Optional[str],
    assembly: McpAssembly,
) -> Tuple[Dict[str, object], Optional[Dict[str, object]]]:
    """Load rendered base template and optional shared overlay payload.

    Args:
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter path.
        shared_config (Optional[str]): Optional shared overlay path override.
        skip_shared (bool): Whether shared overlay loading is disabled.
        profile (Optional[str]): Shared profile or alias value.
        assembly (McpAssembly): Loaded MCP assembly model.

    Returns:
        Tuple[Dict[str, object], Optional[Dict[str, object]]]: Rendered base template and optional shared overlay payload.

    Raises:
        SystemExit: If base template loading fails or shared overlay resolution fails.
    """
    try:
        template_text = load_template_text()
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    template = render_template_text(template_text, repo_root, mcp_python)
    shared = _resolve_shared_overlay(
        repo_root,
        mcp_python,
        shared_config=shared_config,
        skip_shared=skip_shared,
        profile=profile,
        assembly=assembly,
    )
    return template, shared


def _merge_template_with_shared(
    *,
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
) -> Dict[str, object]:
    """Return merged payload with shared overlay applied before base template.

    Args:
        template (Dict[str, object]): Rendered base template payload.
        shared (Optional[Dict[str, object]]): Optional shared overlay payload.

    Returns:
        Dict[str, object]: Merged MCP payload.
    """
    merged: Dict[str, object] = {}
    if shared:
        merged = merge_mcp_config(merged, shared, overwrite=False)
    return merge_mcp_config(merged, template, overwrite=True)


def _collect_managed_server_names(
    *,
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
    assembly: McpAssembly,
) -> Set[str]:
    """Collect server names managed by repo MCP install flows.

    Args:
        template (Dict[str, object]): Rendered base template payload.
        shared (Optional[Dict[str, object]]): Optional rendered shared overlay payload.
        assembly (McpAssembly): MCP assembly model for component-declared servers.

    Returns:
        Set[str]: Server names that should be refreshed or removed by install.
    """
    names = set(_require_mcp_servers_map(template, source='base template').keys())
    if shared:
        names.update(_require_mcp_servers_map(shared, source='shared overlay').keys())
    for component in assembly.components.values():
        servers = component.get('servers')
        if not isinstance(servers, tuple):
            continue
        for server_name in servers:
            if isinstance(server_name, str) and server_name.strip():
                names.add(server_name)
    return names


def _merge_managed_client_payload(
    *,
    existing: Optional[Dict[str, object]],
    managed: Dict[str, object],
    managed_server_names: Set[str],
) -> Dict[str, object]:
    """Merge one managed MCP payload with any custom non-managed client servers.

    Repo-managed server definitions are refreshed from scratch. Custom client-local servers such as
    JetBrains are preserved when they are not part of the repo-managed surface.

    Args:
        existing (Optional[Dict[str, object]]): Existing client config payload.
        managed (Dict[str, object]): Fully rendered repo-managed payload.
        managed_server_names (Set[str]): Server names owned by repo install flows.

    Returns:
        Dict[str, object]: Payload ready to write to disk.
    """
    result: Dict[str, object] = {}
    if existing:
        for key, value in existing.items():
            if key in {'_comment', 'mcpServers'}:
                continue
            result[key] = deepcopy(value)

    result_servers: Dict[str, object] = {}
    if existing:
        existing_servers = existing.get('mcpServers')
        if isinstance(existing_servers, dict):
            for name, config in existing_servers.items():
                if not isinstance(name, str) or name in managed_server_names:
                    continue
                result_servers[name] = deepcopy(config)

    managed_servers = _require_mcp_servers_map(managed, source='managed MCP payload')
    for name, config in managed_servers.items():
        result_servers[name] = deepcopy(config)
    result['mcpServers'] = result_servers
    return result


def _load_mcp_assembly_or_exit(*, root: Path) -> McpAssembly:
    """Load MCP assembly config and translate ConfigError into CLI SystemExit.

    Args:
        root (Path): Input root.

    Returns:
        McpAssembly: Computed result.

    Raises:
        SystemExit: Raised when the operation fails.
    """
    try:
        return load_mcp_assembly(root=root)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc


def _normalize_shared_profile(profile: Optional[str], *, assembly: McpAssembly) -> str:
    """Normalize a shared profile value.

    Args:
        profile (Optional[str]): Raw profile value.
        assembly (McpAssembly): Loaded MCP assembly config.

    Returns:
        str: Lower-cased profile name, defaulting from assembly when missing.
    """
    return assembly.normalize_profile(profile)


def _canonical_shared_profile(profile: Optional[str], *, assembly: McpAssembly) -> str:
    """Resolve profile aliases to canonical profile names.

    Args:
        profile (Optional[str]): Raw or aliased shared profile value.
        assembly (McpAssembly): Loaded MCP assembly config.

    Returns:
        str: Canonical shared profile name.

    Raises:
        SystemExit: If profile cannot be resolved from assembly.
    """
    normalized_profile = _normalize_shared_profile(profile, assembly=assembly)
    try:
        return assembly.canonical_profile(normalized_profile)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc


def _render_profile_overlay(
    profile: str,
    repo_root: str,
    mcp_python: str,
    *,
    assembly: McpAssembly,
) -> Optional[Dict[str, object]]:
    """Render a canonical shared profile overlay.

    Args:
        profile (str): Canonical shared profile.
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter.
        assembly (McpAssembly): Loaded assembly model for profile resolution.

    Returns:
        Optional[Dict[str, object]]: Rendered overlay payload.

    Raises:
        SystemExit: If profile assembly mapping is invalid.
    """
    try:
        exports = assembly.profile_exports(profile)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc
    merged: Dict[str, object] = {'mcpServers': {}}
    merged_servers = _require_mcp_servers_map(merged, source='profile overlay')
    rendered_resources: Dict[str, Dict[str, object]] = {}
    for export in exports:
        resource_name = cast(str, export['resource'])
        source_server = cast(str, export['source_server'])
        export_name = cast(str, export['export_name'])
        if resource_name not in rendered_resources:
            resource_text = _load_component_template_text(resource_name)
            rendered_resources[resource_name] = render_template_text(
                resource_text,
                repo_root,
                mcp_python,
            )
        segment_overlay = rendered_resources[resource_name]
        segment_servers = _require_mcp_servers_map(
            segment_overlay,
            source='profile component overlay',
        )
        if source_server not in segment_servers:
            message = 'MCP component resource "{0}" does not define source server "{1}"'.format(
                resource_name,
                source_server,
            )
            raise SystemExit(message)
        merged_servers[export_name] = deepcopy(segment_servers[source_server])
    servers = _require_mcp_servers_map(merged, source='profile overlay')
    if not servers:
        return None
    return merged


def _load_component_template_text(resource_name: str) -> str:
    """Load MCP component template text from pkgdata.

    Args:
        resource_name (str): MCP pkgdata template filename.

    Returns:
        str: Template text.

    Raises:
        SystemExit: If template resource is missing.
    """
    try:
        payload = read_mcp_pkgdata_text(
            resource_name,
            required=True,
            missing_prefix='Missing MCP template resource',
        )
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    return payload or ''


def _mcp_available() -> bool:
    """Return whether MCP dependencies are available.

    Returns:
        bool: True when MCP deps import successfully.
    """
    required_modules = (
        'anyio',
        'mcp.client.session',
        'mcp.client.stdio',
    )
    for module_name in required_modules:
        try:
            spec = importlib.util.find_spec(module_name)
        except ModuleNotFoundError:
            return False
        if spec is None:
            return False
    return True


def _run_smoke_subprocess(args: SimpleNamespace, resolved_python: str, resolved_root: str) -> int:
    """Run smoke tests in a subprocess when MCP is missing.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.
        resolved_python (str): Python interpreter path.
        resolved_root (str): Repository root path.

    Returns:
        int: Subprocess return code.
    """
    cmd = [resolved_python, '-m', 'di_effect_tooling.mcp', 'smoke', '--mcp-python', resolved_python]
    if args.repo_root_path:
        cmd.extend(['--repo-root', args.repo_root_path])
    if args.timeout:
        cmd.extend(['--timeout', str(args.timeout)])
    if args.servers:
        cmd.extend(['--servers', args.servers])
    if args.mcp_config:
        cmd.extend(['--mcp-config', args.mcp_config])
    if args.use_ai_config:
        cmd.append('--use-ai-config')
    if args.use_junie_config:
        cmd.append('--use-junie-config')
    if not args.write_event:
        cmd.append('--no-event-log')
    if args.event_log_path:
        cmd.extend(['--event-log-path', str(args.event_log_path)])
    env = dict(os.environ)
    env['PYTHONPATH'] = build_repo_pythonpath(Path(resolved_root))
    result = run_command(cmd, cwd=Path(resolved_root), env=env)
    return result.returncode


def _parse_csv(value: Optional[str]) -> List[str]:
    """Parse a comma-separated string into tokens.

    Args:
        value (Optional[str]): Comma-separated value.

    Returns:
        List[str]: Parsed tokens.
    """
    if not value:
        return []
    return [token.strip() for token in value.split(',') if token.strip()]


def _resolve_smoke_config_source(args: SimpleNamespace, config_path: Optional[str]) -> str:
    """Resolve smoke config source label for event payloads.

    Args:
        args (SimpleNamespace): Parsed CLI args.
        config_path (Optional[str]): Resolved config path used by smoke.

    Returns:
        str: Config source label.
    """
    if bool(args.use_ai_config):
        return 'ai_config'
    if bool(args.use_junie_config):
        return 'junie_config'
    if config_path:
        return 'explicit_config'
    return 'rendered_template'


def _assert_no_unresolved_template_vars(payload: Dict[str, object], *, source: str) -> None:
    """Fail when rendered MCP payload still contains unresolved ``${NAME}`` placeholders.

    Args:
        payload (Dict[str, object]): Rendered MCP payload to validate.
        source (str): Source label used in error messages.

    Raises:
        SystemExit: If unresolved placeholders are detected.
    """
    unresolved = _collect_unresolved_template_vars(payload)
    unresolved_required = [
        (value_path, name)
        for value_path, name in unresolved
        if name in _REQUIRED_RESOLVED_TEMPLATE_VARS
    ]
    if not unresolved_required:
        return
    preview_limit = 5
    preview = '; '.join(
        [f'{value_path} -> ${{{name}}}' for value_path, name in unresolved_required[:preview_limit]]
    )
    remaining = len(unresolved_required) - preview_limit
    suffix = ''
    if remaining > 0:
        suffix = f'; ... ({remaining} more)'
    raise SystemExit(
        f'Unresolved MCP template placeholders detected in {source}: {preview}{suffix}'
    )


def _validate_install_payloads(
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
    *,
    root: Path,
) -> None:
    """Validate install payloads before writing merged MCP configs.

    Args:
        template (Dict[str, object]): Rendered base template payload.
        shared (Optional[Dict[str, object]]): Rendered shared overlay payload.
        root (Path): Resolved repository root.
    """
    _assert_no_unresolved_template_vars(template, source='base template')
    _assert_memory_db_path_hygiene(template, root=root, source='base template')
    if shared:
        _assert_no_unresolved_template_vars(shared, source='shared overlay')
        _assert_memory_db_path_hygiene(shared, root=root, source='shared overlay')


def _collect_unresolved_template_vars(
    payload: object,
    *,
    path: str = '$',
) -> List[Tuple[str, str]]:
    """Collect unresolved ``${NAME}`` placeholders from nested payload values.

    Args:
        payload (object): Payload node.
        path (str): Dot/index path for diagnostics.

    Returns:
        List[Tuple[str, str]]: Unresolved placeholder records as ``(path, name)`` tuples.
    """
    return collect_unresolved_template_vars(payload, path=path)


def _assert_memory_db_path_hygiene(
    payload: Dict[str, object],
    *,
    root: Path,
    source: str,
) -> None:
    """Fail when MCP memory storage points to an unsafe repo-local path.

    Args:
        payload (Dict[str, object]): Rendered MCP payload to validate.
        root (Path): Resolved repository root.
        source (str): Source label for error reporting.

    Raises:
        SystemExit: If one or more memory DB path issues are detected.
    """
    issues = _collect_memory_db_path_hygiene_issues(payload, root=root)
    if not issues:
        return
    joined = '; '.join(issues)
    raise SystemExit(f'Unsafe MCP memory storage config detected in {source}: {joined}')


def _collect_memory_db_path_hygiene_issues(
    payload: Dict[str, object],
    *,
    root: Path,
) -> List[str]:
    """Collect memory-local DB path hygiene issues for repo-local paths.

    Args:
        payload (Dict[str, object]): Rendered MCP payload to validate.
        root (Path): Resolved repository root.

    Returns:
        List[str]: Validation issues; empty when compliant or memory-local is absent.
    """
    return collect_memory_db_path_hygiene_issues(payload, root=root)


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


def _resolve_gate_required_servers(
    profile: Optional[str],
    stage: str,
    extra_required: Optional[str],
    *,
    assembly: Optional[McpAssembly] = None,
) -> List[str]:
    """Resolve required server names for a gate run.

    Args:
        profile (Optional[str]): Shared profile.
        stage (str): Normalized gate stage.
        extra_required (Optional[str]): Extra comma-separated required servers.
        assembly (Optional[McpAssembly]): Loaded MCP assembly config.

    Returns:
        List[str]: Ordered unique required servers.

    Raises:
        SystemExit: If stage/profile keys are unknown.
    """
    model = assembly or _load_mcp_assembly_or_exit(root=resolve_repo_root(None))
    canonical_profile = _canonical_shared_profile(profile, assembly=model)
    try:
        required = model.resolve_gate_required_servers(
            canonical_profile,
            stage,
            extra_required=_parse_csv(extra_required),
        )
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc
    return list(required)


def _resolve_gate_invalid_servers(
    required_servers: Iterable[str],
    server_map: Dict[str, object],
) -> List[str]:
    """Return required servers that lack a valid command/url endpoint.

    Args:
        required_servers (Iterable[str]): Server names required by the gate.
        server_map (Dict[str, object]): Mapping of server names to server payloads.

    Returns:
        List[str]: Required server names with no valid `command` or `url`.
    """
    invalid: List[str] = []
    for server_name in required_servers:
        if server_name not in server_map or not _has_gate_endpoint(server_map[server_name]):
            invalid.append(server_name)
    return invalid


def _has_gate_endpoint(raw_server: object) -> bool:
    """Return whether an MCP server payload has a non-empty command or URL.

    Args:
        raw_server (object): MCP server payload object.

    Returns:
        bool: True when `command` or `url` is present and non-empty.
    """
    if not isinstance(raw_server, dict):
        return False
    server_payload = cast(Dict[str, object], raw_server)
    command = server_payload.get('command')
    if isinstance(command, str) and command.strip():
        return True
    url = server_payload.get('url')
    return bool(isinstance(url, str) and url.strip())


def _resolve_gate_event_path(root: Path, event_log_path: Optional[str]) -> Path:
    """Resolve the gate event log path.

    Args:
        root (Path): Repository root path.
        event_log_path (Optional[str]): Optional explicit event log path.

    Returns:
        Path: Absolute event log path.
    """
    if event_log_path:
        return Path(event_log_path).expanduser().resolve()
    return (root / 'var' / 'tools' / 'mcp' / 'events.jsonl').resolve()


def _append_gate_event(path: Path, payload: Dict[str, object]) -> None:
    """Append a gate event payload as a JSONL line.

    Args:
        path (Path): JSONL event file path.
        payload (Dict[str, object]): Event fields to append.
    """
    _append_mcp_event(path, event='mcp_gate', payload=payload)


def _append_mcp_event(path: Path, *, event: str, payload: Dict[str, object]) -> None:
    """Append an MCP event payload as a JSONL line.

    Args:
        path (Path): JSONL event file path.
        event (str): Event type.
        payload (Dict[str, object]): Event fields to append.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    envelope: Dict[str, object] = {
        'event': event,
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
    }
    envelope.update(payload)
    with path.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(envelope, ensure_ascii=True))
        handle.write('\n')


def _resolve_pycharm_servers(
    value: Optional[str],
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
    default_names: Iterable[str],
) -> List[str]:
    """Resolve PyCharm server names to enable.

    Args:
        value (Optional[str]): Comma-separated names or "all".
        template (Dict[str, object]): Base MCP template data.
        shared (Optional[Dict[str, object]]): Shared MCP overlay data.
        default_names (Iterable[str]): Default server names.

    Returns:
        List[str]: Resolved server names.
    """
    if value:
        if value.strip().lower() == 'all':
            names = set(_require_mcp_servers_map(template, source='base template').keys())
            if shared:
                names.update(_require_mcp_servers_map(shared, source='shared overlay').keys())
            return sorted(names)
        return _parse_csv(value)
    return list(default_names)


def _require_mcp_servers_map(payload: Dict[str, object], *, source: str) -> Dict[str, object]:
    """Require ``mcpServers`` object field from an MCP payload.

    Args:
        payload (Dict[str, object]): Input payload.
        source (str): Input source.

    Returns:
        Dict[str, object]: Computed result.

    Raises:
        SystemExit: Raised when the operation fails.
    """
    if 'mcpServers' not in payload:
        raise SystemExit(f'Missing "mcpServers" object in {source}.')
    servers = payload['mcpServers']
    if not isinstance(servers, dict):
        raise SystemExit(f'Expected "mcpServers" object in {source}.')
    return cast(Dict[str, object], servers)


def _should_enable_all_pycharm_servers(
    *,
    value: Optional[str],
    shared: Optional[Dict[str, object]],
    shared_config: Optional[str],
    profile: Optional[str],
    assembly: McpAssembly,
) -> bool:
    """Return whether install should auto-enable all PyCharm MCP servers.

    Args:
        value (Optional[str]): Explicit --pycharm-servers value.
        shared (Optional[Dict[str, object]]): Resolved shared overlay payload.
        shared_config (Optional[str]): Explicit shared config override path.
        profile (Optional[str]): Selected shared profile.
        assembly (McpAssembly): Loaded MCP assembly config.

    Returns:
        bool: True when all merged servers should be enabled in PyCharm by default.
    """
    if value is not None:
        return False
    if not shared:
        return False
    if shared_config:
        return True
    canonical_profile = _canonical_shared_profile(profile, assembly=assembly)
    return not assembly.is_default_profile(canonical_profile)


def _resolve_client_mcp_target(client: Dict[str, str]) -> Optional[str]:
    """Return the tracked MCP target for one client, when declared.

    Args:
        client (Dict[str, str]): Selected local client descriptor.

    Returns:
        Optional[str]: Target alias/name used for payload adaptation, or ``None`` when no target rules are declared for the client.
    """
    client_key = str(client.get('key', '')).strip().lower()
    if not client_key:
        return None
    rules = load_mcp_target_rules()
    if not rules.has_target(client_key):
        return None
    return client_key


def _diagnose_mcp_config_path(
    config_path: Path,
    *,
    target: Optional[str],
    runtime_spec: McpRuntimeSpec,
) -> Tuple[bool, str]:
    """Diagnose a concrete MCP config file.

    Args:
        config_path (Path): MCP config file path.
        target (Optional[str]): Target alias/name whose tracked payload mutations must already be applied.
        runtime_spec (McpRuntimeSpec): Runtime policy for host normalization.

    Returns:
        Tuple[bool, str]: Boolean status and human-readable detail.
    """
    if not config_path.is_file():
        return False, f'{config_path} not found'
    try:
        payload = read_json(config_path)
    except json.JSONDecodeError as exc:
        return False, f'{config_path} contains invalid JSON: {exc.msg}'
    except TypeError as exc:
        return False, f'{config_path}: {exc}'
    if payload is None:
        return False, f'{config_path} is empty'
    try:
        servers = _require_mcp_servers_map(payload, source=str(config_path))
    except SystemExit as exc:
        return False, str(exc)
    if not servers:
        return False, f'{config_path} defines no MCP servers'
    if target is not None:
        sanitized = sanitize_mcp_payload_for_target(payload, target=target)
        normalized = normalize_mcp_payload_for_host(sanitized, runtime_spec=runtime_spec)
        missing_required_servers = _collect_missing_target_servers(servers, target=target)
        if normalized != payload or missing_required_servers:
            return False, _build_target_drift_detail(
                config_path,
                payload,
                normalized,
                runtime_spec=runtime_spec,
                missing_required_servers=missing_required_servers,
            )
    return True, f'{config_path} ({len(servers)} servers)'


def _collect_missing_target_servers(
    servers: Dict[str, object],
    *,
    target: str,
) -> Tuple[str, ...]:
    """Return required managed servers missing from one target-specific config payload.

    Args:
        servers (Dict[str, object]): Parsed MCP server map.
        target (str): Target alias/name used for adaptation.

    Returns:
        Tuple[str, ...]: Missing managed server names required by the tracked target family.
    """
    rules = load_mcp_target_rules()
    canonical_target = rules.canonical_target(target)
    if canonical_target != LOCAL_CLIENT_TARGET:
        return ()
    required_servers = ('desktop-commander',)
    return tuple(name for name in required_servers if name not in servers)


def _build_target_drift_detail(
    config_path: Path,
    payload: Dict[str, object],
    sanitized: Optional[Dict[str, object]],
    *,
    runtime_spec: McpRuntimeSpec,
    missing_required_servers: Tuple[str, ...] = (),
) -> str:
    """Describe why a target-adapted MCP config needs tracked rules reapplied.

    Args:
        config_path (Path): Config file path being diagnosed.
        payload (Dict[str, object]): Original parsed MCP config payload.
        sanitized (Optional[Dict[str, object]]): Sanitized payload after local-safety filtering.
        runtime_spec (McpRuntimeSpec): Runtime policy for host normalization.
        missing_required_servers (Tuple[str, ...]): Managed servers required by the tracked
            target that are absent from the concrete config payload.

    Returns:
        str: Human-readable remediation detail for the safety drift.
    """
    issues: List[str] = []
    original_servers = _require_mcp_servers_map(payload, source=str(config_path))
    sanitized_payload = sanitized or {}
    sanitized_servers = _require_mcp_servers_map(
        sanitized_payload,
        source=f'sanitized {config_path}',
    )
    if 'desktop-commander' in missing_required_servers:
        issues.append('add desktop-commander')
    elif 'desktop-commander' in original_servers and 'desktop-commander' not in sanitized_servers:
        issues.append('remove desktop-commander')
    if original_servers.get('memory') != sanitized_servers.get('memory'):
        issues.append('replace semantic memory with official server-memory')
    original_cmd_wrappers = _payload_uses_windows_wrappers(
        payload,
        runtime_spec=runtime_spec,
    )
    sanitized_cmd_wrappers = _payload_uses_windows_wrappers(
        sanitized_payload,
        runtime_spec=runtime_spec,
    )
    if original_cmd_wrappers != sanitized_cmd_wrappers:
        if sanitized_cmd_wrappers:
            wrapper_suffix = runtime_spec.host_command_policy.windows_wrapper_suffix
            issues.append(
                'rewrite managed launchers to Windows {0} wrappers'.format(wrapper_suffix)
            )
        else:
            issues.append('remove Windows launcher wrappers for the current host')
    detail = ', '.join(issues) or 'reapply tracked target rules'
    return f'{config_path} needs refresh: {detail}'


def _payload_uses_windows_wrappers(
    payload: Dict[str, object],
    *,
    runtime_spec: McpRuntimeSpec,
) -> bool:
    """Return whether any MCP server command uses the tracked Windows wrapper suffix.

    Args:
        payload (Dict[str, object]): Rendered MCP payload.
        runtime_spec (McpRuntimeSpec): Runtime policy for host normalization.

    Returns:
        bool: True when any server command uses the tracked Windows wrapper suffix.
    """
    wrapper_suffix = runtime_spec.host_command_policy.windows_wrapper_suffix.lower()
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return False
    for server in servers.values():
        if not isinstance(server, dict):
            continue
        server_payload = cast(Dict[str, object], server)
        command = server_payload.get('command')
        if isinstance(command, str) and command.strip().lower().endswith(wrapper_suffix):
            return True
    return False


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
