"""Unified MCP CLI (install, smoke, render, paths).

Responsibility: Provide CLI entry points for MCP setup and diagnostics.
Usage: Invoke via `python -m di_effect_tooling.mcp <command>`.
Boundary: Orchestrates CLI flows; delegates to di_effect_tooling.mcp.runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.bootstrap import apply_repo_pythonpath
from di_effect_tooling.mcp.runtime.clients import available_client_names
from di_effect_tooling.mcp.runtime.clients import default_ai_path
from di_effect_tooling.mcp.runtime.clients import default_junie_path
from di_effect_tooling.mcp.runtime.clients import resolve_clients
from di_effect_tooling.mcp.runtime.config import merge_mcp_config
from di_effect_tooling.mcp.runtime.config import merge_mcp_config_file
from di_effect_tooling.mcp.runtime.config import render_template
from di_effect_tooling.mcp.runtime.config import render_template_text
from di_effect_tooling.mcp.runtime.config import write_json
from di_effect_tooling.mcp.runtime.paths import build_repo_pythonpath
from di_effect_tooling.mcp.runtime.paths import resolve_repo_root
from di_effect_tooling.mcp.runtime.pycharm import resolve_pycharm_root
from di_effect_tooling.mcp.runtime.pycharm import update_pycharm_servers
from di_effect_tooling.mcp.runtime.smoke import resolve_config
from di_effect_tooling.mcp.runtime.smoke import run_smoke_sync
from di_effect_tooling.mcp.runtime.spec import load_mcp_runtime_spec
from di_effect_tooling.mcp.runtime.templates import load_docs_memory_shared_template_text
from di_effect_tooling.mcp.runtime.templates import load_gitlab_shared_template_text
from di_effect_tooling.mcp.runtime.templates import load_shared_template_text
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
    'paths',
    'list_clients',
    'main',
]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage di-effect MCP configs.', add_completion=False)
_SHARED_PROFILE_DEFAULT = 'default'
_SHARED_PROFILE_GITLAB = 'gitlab-first'
_SHARED_PROFILE_DOCS_MEMORY = 'docs-memory'
_SHARED_PROFILES = (
    _SHARED_PROFILE_DEFAULT,
    _SHARED_PROFILE_GITLAB,
    _SHARED_PROFILE_DOCS_MEMORY,
)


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
        help='PyCharm config root override.',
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
    profile: str = typer.Option(
        _SHARED_PROFILE_DEFAULT,
        '--profile',
        help='Shared overlay profile: default, gitlab-first, or docs-memory.',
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
        profile (str): Shared overlay profile.
        skip_shared (bool): Skip merging shared MCP config overlay.
        skip_venv (bool): Skip creating the MCP venv.
        skip_pycharm (bool): Skip updating PyCharm MCP settings.
        skip_ai (bool): Skip updating the AI Assistant MCP config.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section path.
        log_json (bool): Emit JSON logs.

    Returns:
        int: Exit code.

    Raises:
        SystemExit: If MCP clients are missing or templates are unavailable.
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
    runtime_spec = load_mcp_runtime_spec(root=root)
    root_str = str(root)
    resolved_python = resolve_mcp_python(
        root_str,
        args.mcp_python,
        args.python_cmd,
        not args.skip_venv,
        spec=runtime_spec,
    )
    try:
        template_text = load_template_text()
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    template = render_template_text(template_text, root_str, resolved_python)

    shared = _resolve_shared_overlay(
        root_str,
        resolved_python,
        shared_config=args.shared_config,
        skip_shared=args.skip_shared,
        profile=args.profile,
    )

    overrides = {}
    if args.junie_config:
        overrides['junie'] = args.junie_config
    if args.ai_config:
        overrides['ai'] = args.ai_config
    try:
        client_configs = resolve_clients(
            args.clients,
            skip_ai=args.skip_ai,
            overrides=overrides,
            strict=True,
        )
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if not client_configs:
        names = ', '.join(available_client_names())
        raise SystemExit(f'No MCP clients selected. Available clients: {names}.')

    for client in client_configs:
        if shared:
            merge_mcp_config_file(client['config_path'], shared, overwrite=False)
        merge_mcp_config_file(client['config_path'], template, overwrite=True)
        emit_line('Updated MCP config:', client['config_path'])

    if not args.skip_pycharm:
        server_names = _resolve_pycharm_servers(
            args.pycharm_servers,
            template,
            shared,
            runtime_spec.default_server_names,
        )
        pycharm_root = resolve_pycharm_root(args.pycharm_config_root)
        xml_path = update_pycharm_servers(pycharm_root, server_names)
        emit_line('Updated PyCharm MCP config:', xml_path)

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
        help='Load the default AI Assistant MCP config (~/.ai/mcp/mcp.json).',
    ),
    use_junie_config: bool = typer.Option(
        False,
        '--use-junie-config',
        help='Load the default Junie MCP config (~/.junie/mcp/mcp.json).',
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
    profile: str = typer.Option(
        _SHARED_PROFILE_DEFAULT,
        '--profile',
        help='Shared overlay profile: default, gitlab-first, or docs-memory.',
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
        profile (str): Shared overlay profile.
        skip_shared (bool): Skip merging shared MCP config overlay.
        output_path (Optional[str]): Output file path.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section path.
        log_json (bool): Emit JSON logs.

    Returns:
        int: Exit code.

    Raises:
        SystemExit: If MCP template files are missing.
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
    root_str = str(root)
    resolved_python = resolve_mcp_python(
        root_str,
        args.mcp_python,
        args.python_cmd,
        args.ensure_venv_flag,
    )
    try:
        template_text = load_template_text()
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    template = render_template_text(template_text, root_str, resolved_python)

    merged = {}
    shared = _resolve_shared_overlay(
        root_str,
        resolved_python,
        shared_config=args.shared_config,
        skip_shared=args.skip_shared,
        profile=args.profile,
    )
    if shared:
        merged = merge_mcp_config(merged, shared, overwrite=False)
    merged = merge_mcp_config(merged, template, overwrite=True)

    if args.output_path:
        write_json(args.output_path, merged)
        emit_line('Rendered MCP config written to:', args.output_path)
        return 0

    emit_line(json.dumps(merged, indent=2), flush=True)
    return 0


@app.command()
def doctor(  # noqa: PLR0913, C901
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
    profile: str = typer.Option(
        _SHARED_PROFILE_DEFAULT,
        '--profile',
        help='Shared overlay profile: default, gitlab-first, or docs-memory.',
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
        profile (str): Shared overlay profile name.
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

    checks: List[Dict[str, object]] = []

    def _record(name: str, ok: bool, detail: str, *, required: bool = True) -> None:
        checks.append({'name': name, 'ok': ok, 'required': required, 'detail': detail})

    root = resolve_repo_root(args.repo_root_path)
    _record('repo_root', root.exists(), str(root))

    runtime_spec = load_mcp_runtime_spec(root=root)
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

    for tool_name, required in (('npx', True), ('uvx', True), ('docker', False)):
        path_value = find_executable(tool_name)
        _record(
            f'exe_{tool_name}',
            path_value is not None,
            path_value or f'{tool_name} not found',
            required=required,
        )

    try:
        load_template_text()
        _record('base_template', True, 'Base MCP template is available.')
    except FileNotFoundError as exc:
        _record('base_template', False, str(exc))

    try:
        _resolve_shared_overlay(
            str(root),
            resolved_python,
            shared_config=args.shared_config,
            skip_shared=args.skip_shared,
            profile=args.profile,
        )
        _record('shared_overlay', True, 'Shared overlay resolved.')
    except SystemExit as exc:
        _record('shared_overlay', False, str(exc))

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
        config_parent = Path(client['config_path']).expanduser().parent
        _record(
            f'client_{client["key"]}',
            config_parent.exists(),
            f'{client["config_path"]} (parent: {config_parent})',
        )

    if args.strict:
        ok = all(bool(entry['ok']) for entry in checks)
    else:
        ok = all(bool(entry['ok']) or not bool(entry['required']) for entry in checks)
    payload = {
        'ok': ok,
        'strict': bool(args.strict),
        'repo_root': str(root),
        'checks': checks,
    }
    if args.json_output:
        emit_line(json.dumps(payload, indent=2), flush=True)
    else:
        mode_label = 'strict' if args.strict else 'default'
        emit_line('MCP doctor status:', 'ok' if ok else 'failed')
        emit_line('MCP doctor mode:', mode_label)
        for entry in checks:
            status = 'ok' if entry['ok'] else 'fail'
            suffix = '' if entry['required'] else ' (optional)'
            emit_line(f'- {entry["name"]}: {status}{suffix} - {entry["detail"]}')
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
        help='PyCharm config root override.',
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
    emit_line('repo_root:', str(root))
    emit_line('pycharm_root:', resolve_pycharm_root(args.pycharm_config_root))
    emit_line('junie_config:', default_junie_path())
    emit_line('ai_config:', default_ai_path())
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
    for client in clients:
        emit_line(f'{client["label"]}: {client["config_path"]}')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _resolve_shared_overlay(
    repo_root: str,
    mcp_python: str,
    *,
    shared_config: Optional[str],
    skip_shared: bool,
    profile: str,
) -> Optional[Dict[str, object]]:
    """Resolve and render a shared MCP overlay from file or profile.

    Args:
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter path.
        shared_config (Optional[str]): Shared config file override.
        skip_shared (bool): Whether to skip shared overlays.
        profile (str): Shared overlay profile.

    Returns:
        Optional[Dict[str, object]]: Rendered shared overlay payload.

    Raises:
        SystemExit: If profile is unknown or shared_config does not exist.
    """
    if skip_shared:
        return None
    normalized_profile = (profile or _SHARED_PROFILE_DEFAULT).strip().lower()
    if normalized_profile not in _SHARED_PROFILES:
        allowed = ', '.join(_SHARED_PROFILES)
        raise SystemExit(f'Unknown MCP profile: {profile}. Allowed: {allowed}.')
    if shared_config:
        overlay_path = Path(shared_config).expanduser().resolve()
        if not overlay_path.exists():
            raise SystemExit(f'Shared MCP config not found: {overlay_path}')
        return render_template(overlay_path, repo_root, mcp_python)
    if normalized_profile == _SHARED_PROFILE_GITLAB:
        shared_text = load_gitlab_shared_template_text()
        if not shared_text:
            return None
        return render_template_text(shared_text, repo_root, mcp_python)
    if normalized_profile == _SHARED_PROFILE_DOCS_MEMORY:
        base_text = load_shared_template_text()
        docs_text = load_docs_memory_shared_template_text()
        base_overlay = (
            render_template_text(base_text, repo_root, mcp_python)
            if base_text
            else {'mcpServers': {}}
        )
        docs_overlay = (
            render_template_text(docs_text, repo_root, mcp_python)
            if docs_text
            else {'mcpServers': {}}
        )
        merged = merge_mcp_config(base_overlay, docs_overlay, overwrite=True)
        servers = merged.get('mcpServers')
        if not isinstance(servers, dict) or not servers:
            return None
        return merged
    shared_text = load_shared_template_text()
    if not shared_text:
        return None
    return render_template_text(shared_text, repo_root, mcp_python)


def _mcp_available() -> bool:
    """Return whether MCP dependencies are available.

    Returns:
        bool: True when MCP deps import successfully.
    """
    try:
        import anyio  # noqa: F401
        from mcp.client.session import ClientSession  # noqa: F401
        from mcp.client.stdio import StdioServerParameters  # noqa: F401
        from mcp.client.stdio import stdio_client  # noqa: F401
    except ImportError:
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
            names = set(template.get('mcpServers', {}).keys())
            if shared:
                names.update(shared.get('mcpServers', {}).keys())
            return sorted(names)
        return _parse_csv(value)
    return list(default_names)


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
