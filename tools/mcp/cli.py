"""Unified MCP CLI (install, smoke, render, paths).

Responsibility: Provide CLI entry points for MCP setup and diagnostics.
Usage: Invoke via `python -m tools.mcp.cli <command>`.
Boundary: Orchestrates CLI flows; delegates to tools.mcp.runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options

from tools.mcp.runtime.bootstrap import _apply_repo_pythonpath
from tools.mcp.runtime.clients import _default_ai_path
from tools.mcp.runtime.clients import _default_junie_path
from tools.mcp.runtime.clients import _resolve_clients
from tools.mcp.runtime.config import _merge_mcp_config
from tools.mcp.runtime.config import _merge_mcp_config_file
from tools.mcp.runtime.config import _render_template
from tools.mcp.runtime.config import _write_json
from tools.mcp.runtime.paths import _resolve_repo_root
from tools.mcp.runtime.paths import _shared_template_path
from tools.mcp.runtime.paths import _template_path
from tools.mcp.runtime.pycharm import _resolve_pycharm_root
from tools.mcp.runtime.pycharm import _update_pycharm_servers
from tools.mcp.runtime.smoke import DEFAULT_TIMEOUT
from tools.mcp.runtime.smoke import _resolve_config
from tools.mcp.runtime.smoke import _run_smoke_sync
from tools.mcp.runtime.venv import _resolve_mcp_python

# ============================================================================
# Config
# ============================================================================

DEFAULT_SERVER_NAMES = ['di-effect-ssot', 'di-effect-runbook', 'di-effect-agents']

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage di-effect MCP configs.', add_completion=False)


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
    """Install MCP configs and supporting files."""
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

    root = _resolve_repo_root(args.repo_root_path)
    root_str = str(root)
    resolved_python = _resolve_mcp_python(
        root_str,
        args.mcp_python,
        args.python_cmd,
        not args.skip_venv,
    )
    template_file = _template_path(root)
    if not template_file.exists():
        message = f'Template not found: {template_file}'
        raise SystemExit(message)
    template = _render_template(template_file, root_str, resolved_python)

    shared = None
    if not args.skip_shared:
        overlay_path = (
            Path(args.shared_config).expanduser()
            if args.shared_config
            else _shared_template_path(root)
        )
        if overlay_path.exists():
            shared = _render_template(overlay_path, root_str, resolved_python)

    overrides = {}
    if args.junie_config:
        overrides['junie'] = args.junie_config
    if args.ai_config:
        overrides['ai'] = args.ai_config
    clients = _resolve_clients(args.clients, skip_ai=args.skip_ai, overrides=overrides)
    if not clients:
        raise SystemExit('No MCP clients selected.')

    for client in clients:
        if shared:
            _merge_mcp_config_file(client['config_path'], shared, overwrite=False)
        _merge_mcp_config_file(client['config_path'], template, overwrite=True)
        emit_line('Updated MCP config:', client['config_path'])

    if not args.skip_pycharm:
        server_names = _resolve_pycharm_servers(args.pycharm_servers, template, shared)
        pycharm_root = _resolve_pycharm_root(args.pycharm_config_root)
        xml_path = _update_pycharm_servers(pycharm_root, server_names)
        emit_line('Updated PyCharm MCP config:', xml_path)

    emit_line('MCP install complete.')
    return 0


@app.command()
def smoke(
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
    timeout: int = typer.Option(
        DEFAULT_TIMEOUT,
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
    """Run MCP smoke tests against configured servers."""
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

    config_path = args.mcp_config
    if args.use_ai_config:
        config_path = _default_ai_path()
    elif args.use_junie_config:
        config_path = _default_junie_path()

    config, resolved_root, _ = _resolve_config(
        repo_root_path=args.repo_root_path,
        mcp_python=args.mcp_python,
        python_cmd=args.python_cmd,
        ensure_venv_flag=args.ensure_venv_flag,
        config_path=config_path,
    )
    server_names = _parse_csv(args.servers)
    results = _run_smoke_sync(config, resolved_root, args.timeout, server_names)
    print(json.dumps(results, indent=2), flush=True)
    return 0


@app.command()
def render(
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
    """Render MCP config to stdout or a file."""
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

    root = _resolve_repo_root(args.repo_root_path)
    root_str = str(root)
    resolved_python = _resolve_mcp_python(
        root_str,
        args.mcp_python,
        args.python_cmd,
        args.ensure_venv_flag,
    )
    template_file = _template_path(root)
    if not template_file.exists():
        message = f'Template not found: {template_file}'
        raise SystemExit(message)
    template = _render_template(template_file, root_str, resolved_python)

    merged = {}
    if not args.skip_shared:
        overlay_path = (
            Path(args.shared_config).expanduser()
            if args.shared_config
            else _shared_template_path(root)
        )
        if overlay_path.exists():
            shared = _render_template(overlay_path, root_str, resolved_python)
            merged = _merge_mcp_config(merged, shared, overwrite=False)
    merged = _merge_mcp_config(merged, template, overwrite=True)

    if args.output_path:
        _write_json(args.output_path, merged)
        emit_line('Rendered MCP config written to:', args.output_path)
        return 0

    print(json.dumps(merged, indent=2), flush=True)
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
    """Show resolved MCP-related paths."""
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

    root = _resolve_repo_root(args.repo_root_path)
    emit_line('repo_root:', str(root))
    emit_line('pycharm_root:', _resolve_pycharm_root(args.pycharm_config_root))
    emit_line('junie_config:', _default_junie_path())
    emit_line('ai_config:', _default_ai_path())
    return 0


@app.command('list')
def list_clients(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """List MCP client config paths."""
    args = SimpleNamespace()
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    clients = _resolve_clients(None)
    for client in clients:
        emit_line(f"{client['label']}: {client['config_path']}")
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _parse_csv(value: Optional[str]) -> List[str]:
    if not value:
        return []
    return [token.strip() for token in value.split(',') if token.strip()]


def _resolve_pycharm_servers(
    value: Optional[str],
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
) -> List[str]:
    if value:
        if value.strip().lower() == 'all':
            names = set(template.get('mcpServers', {}).keys())
            if shared:
                names.update(shared.get('mcpServers', {}).keys())
            return sorted(names)
        return _parse_csv(value)
    return list(DEFAULT_SERVER_NAMES)


def _run_cli(argv: Optional[List[str]] = None, *, prog_name: Optional[str] = None) -> int:
    """Run the MCP CLI with optional argv override."""
    _apply_repo_pythonpath(Path(__file__))
    if argv is not None:
        base = prog_name or sys.argv[0]
        sys.argv = [base, *list(argv)]
    return run_app(app)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return _run_cli()


if __name__ == '__main__':
    raise SystemExit(main())
