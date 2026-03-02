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
from di_effect_tooling.mcp.runtime.templates import load_shared_template_text
from di_effect_tooling.mcp.runtime.templates import load_template_text
from di_effect_tooling.mcp.runtime.venv import resolve_mcp_python
from di_effect_tooling.process.commands import run_command

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'install',
    'smoke',
    'render',
    'paths',
    'list_clients',
    'main',
]

# ============================================================================
# Types and Constants
# ============================================================================

app = typer.Typer(help='Manage di-effect MCP configs.', add_completion=False)

# ============================================================================
# Public API
# ============================================================================


@app.command()
def install(  # noqa: C901, PLR0913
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

    shared = None
    if not args.skip_shared:
        if args.shared_config:
            overlay_path = Path(args.shared_config).expanduser()
            if overlay_path.exists():
                shared = render_template(overlay_path, root_str, resolved_python)
        else:
            shared_text = load_shared_template_text()
            if shared_text:
                shared = render_template_text(shared_text, root_str, resolved_python)

    overrides = {}
    if args.junie_config:
        overrides['junie'] = args.junie_config
    if args.ai_config:
        overrides['ai'] = args.ai_config
    client_configs = resolve_clients(args.clients, skip_ai=args.skip_ai, overrides=overrides)
    if not client_configs:
        raise SystemExit('No MCP clients selected.')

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
    results = run_smoke_sync(config, resolved_root, args.timeout, server_names)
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
    if not args.skip_shared:
        if args.shared_config:
            overlay_path = Path(args.shared_config).expanduser()
            if overlay_path.exists():
                shared = render_template(overlay_path, root_str, resolved_python)
                merged = merge_mcp_config(merged, shared, overwrite=False)
        else:
            shared_text = load_shared_template_text()
            if shared_text:
                shared = render_template_text(shared_text, root_str, resolved_python)
                merged = merge_mcp_config(merged, shared, overwrite=False)
    merged = merge_mcp_config(merged, template, overwrite=True)

    if args.output_path:
        write_json(args.output_path, merged)
        emit_line('Rendered MCP config written to:', args.output_path)
        return 0

    emit_line(json.dumps(merged, indent=2), flush=True)
    return 0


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


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: Exit code.
    """
    return _run_cli()


# ============================================================================
# Private Helpers
# ============================================================================


def _mcp_available() -> bool:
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.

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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
    """
    apply_repo_pythonpath(Path(__file__))
    if argv is not None:
        base = prog_name or sys.argv[0]
        sys.argv = [base, *list(argv)]
    return run_app(app)


# ============================================================================
# Module State
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
