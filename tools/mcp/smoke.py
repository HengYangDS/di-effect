"""MCP smoke test for di-effect servers (STDIO).

Responsibility: Verify MCP server connectivity and basic tool calls.
Usage: Run as a CLI command or in CI to validate MCP wiring.
Boundary: Launches local MCP subprocesses only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[1]
_PKG_PATHS = [
    REPO_ROOT / 'packages' / 'di-effect-cli' / 'src',
    REPO_ROOT / 'packages' / 'di-effect-core' / 'src',
    REPO_ROOT / 'packages' / 'di-effect-compat' / 'src',
    REPO_ROOT / 'packages' / 'di-effect-stdlib' / 'src',
    REPO_ROOT,
]
for _path in _PKG_PATHS:
    _path_str = str(_path)
    if _path_str not in sys.path and _path.exists():
        sys.path.insert(0, _path_str)
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

try:  # noqa: E402
    import anyio
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    anyio = None

try:  # noqa: E402
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters
    from mcp.client.stdio import stdio_client
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    ClientSession = None
    StdioServerParameters = None
    stdio_client = None

from shared import _default_ai_path  # noqa: E402
from shared import _default_junie_path  # noqa: E402
from shared import _default_repo_root  # noqa: E402
from shared import _ensure_dir  # noqa: E402
from shared import _ensure_venv  # noqa: E402
from shared import _load_template  # noqa: E402
from shared import _python_version  # noqa: E402
from shared import _read_json  # noqa: E402

from di_effect_cli.runtime import run_app  # noqa: E402
from di_effect_cli.runtime import typer  # noqa: E402
from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402

# ============================================================================
# Config
# ============================================================================

DEFAULT_TIMEOUT = 20

TOOL_CALLS = {
    'di-effect-ssot': ('ssot_paths', None),
    'di-effect-runbook': ('runbook_get', {'command': '`python -m tools.mcp.install`'}),
    'di-effect-agents': ('agents_doctor', {'json_lines': True}),
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Smoke test di-effect MCP servers.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    repo_root: str = typer.Option(
        None,
        '--repo-root',
        help='Repository root (defaults to auto-detected).',
    ),
    mcp_python: str = typer.Option(
        None,
        '--mcp-python',
        help='Explicit MCP python interpreter.',
    ),
    python_cmd: str = typer.Option(
        sys.executable,
        '--python',
        help='Python interpreter to create MCP venv when needed.',
    ),
    ensure_venv: bool = typer.Option(
        False,
        '--ensure-venv',
        help='Create MCP venv when missing.',
    ),
    timeout: int = typer.Option(
        DEFAULT_TIMEOUT,
        '--timeout',
        help='Timeout per server (seconds).',
    ),
    servers: str = typer.Option(
        '',
        '--servers',
        help='Comma-separated server names to test (default: all in config).',
    ),
    mcp_config: str = typer.Option(
        '',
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
    config_path: str = CONFIG_OPTION,
    config_section: str = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the MCP smoke test.

    Args:
        ctx (typer.Context): Typer context.
        repo_root (str): Repo root override.
        mcp_python (str): Explicit MCP python interpreter.
        python_cmd (str): Python interpreter for MCP venv creation.
        ensure_venv (bool): Whether to create the MCP venv if missing.
        timeout (int): Per-server timeout in seconds.
        servers (str): Comma-separated MCP server names to test.
        mcp_config (str): Path to an MCP config override.
        use_ai_config (bool): Whether to use the AI Assistant MCP config.
        use_junie_config (bool): Whether to use the Junie MCP config.
        config_path (str): Shared config path override.
        config_section (str): Shared config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.

    Raises:
        SystemExit: If MCP dependencies are missing or flags conflict.
    """
    if (
        anyio is None
        or ClientSession is None
        or StdioServerParameters is None
        or stdio_client is None
    ):
        raise SystemExit('Missing dependency: install "mcp" to run MCP smoke test.')
    args = SimpleNamespace(
        repo_root=repo_root,
        mcp_python=mcp_python,
        python_cmd=python_cmd,
        ensure_venv=ensure_venv,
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

    config_source = args.mcp_config
    if args.use_ai_config:
        config_source = _default_ai_path()
    elif args.use_junie_config:
        config_source = _default_junie_path()

    resolved_repo_root = args.repo_root or ''
    config = None
    if config_source:
        config = _load_config_from_path(config_source)
        if not resolved_repo_root:
            inferred_root = _infer_repo_root_from_config(config)
            if inferred_root:
                resolved_repo_root = inferred_root
    if not resolved_repo_root:
        resolved_repo_root = str(_default_repo_root())
    resolved_repo_root = os.path.abspath(resolved_repo_root)

    if config is None:
        resolved_mcp_python = _resolve_mcp_python(
            resolved_repo_root,
            args.mcp_python,
            args.python_cmd,
            args.ensure_venv,
        )
        config = _load_config_from_template(resolved_repo_root, resolved_mcp_python)

    server_names = [name.strip() for name in args.servers.split(',') if name.strip()]
    anyio.run(_run_smoke, config, resolved_repo_root, args.timeout, server_names)
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _venv_python_path(repo_root):
    if sys.platform.startswith('win'):
        return os.path.join(repo_root, 'var', 'venvs', 'mcp', 'Scripts', 'python.exe')
    return os.path.join(repo_root, 'var', 'venvs', 'mcp', 'bin', 'python')


def _resolve_mcp_python(repo_root, mcp_python, python_cmd, ensure_venv):
    if mcp_python:
        return mcp_python
    candidate = _venv_python_path(repo_root)
    if os.path.exists(candidate):
        return candidate
    if not ensure_venv:
        return python_cmd
    major, minor = _python_version(python_cmd)
    if (major, minor) < (3, 10):
        raise SystemExit(
            'Python >= 3.10 required for MCP venv. '
            'Run with a 3.10+ interpreter or pass --mcp-python <path>.'
        )
    venv_path = os.path.join(repo_root, 'var', 'venvs', 'mcp')
    return _ensure_venv(venv_path, python_cmd)


def _smoke_dir(repo_root):
    return os.path.join(repo_root, 'var', 'tools', 'mcp', 'smoke')


def _agents_dir(repo_root):
    return os.path.join(repo_root, 'var', 'tools', 'mcp', 'agents_smoke')


def _load_config_from_path(path):
    path = os.path.expanduser(path)
    if not os.path.exists(path):
        raise SystemExit('MCP config not found: %s' % path)
    config = _read_json(path)
    if config is None:
        raise SystemExit('MCP config empty: %s' % path)
    if not isinstance(config, dict) or 'mcpServers' not in config:
        raise SystemExit('Invalid MCP config: %s' % path)
    return config


def _load_config_from_template(repo_root, mcp_python):
    template_path = os.path.join(repo_root, 'tools', 'mcp', 'mcp.json')
    if not os.path.exists(template_path):
        raise SystemExit('Template not found: %s' % template_path)
    return _load_template(template_path, repo_root, mcp_python)


def _infer_repo_root_from_config(config):
    servers = config.get('mcpServers')
    if not isinstance(servers, dict):
        return None
    for server in servers.values():
        if not isinstance(server, dict):
            continue
        args = server.get('args')
        if isinstance(args, list):
            for idx, token in enumerate(args):
                if token == '--root' and idx + 1 < len(args):
                    candidate = args[idx + 1]
                    if isinstance(candidate, str) and candidate:
                        return candidate
        cwd = server.get('cwd')
        if isinstance(cwd, str) and cwd:
            return cwd
    return None


def _tool_call_for(name):
    return TOOL_CALLS.get(name)


def _build_env(server_env, extra_env=None):
    env = {}
    if server_env:
        env.update(server_env)
    if extra_env:
        env.update(extra_env)
    env.setdefault('PYTHONFAULTHANDLER', '1')
    env.setdefault('PYTHONASYNCIODEBUG', '1')
    return env


def _ensure_agents_layout(repo_root, mcp_python, pythonpath, agents_dir):
    env = os.environ.copy()
    if pythonpath:
        env['PYTHONPATH'] = pythonpath
    env['AGENTS_DIR'] = agents_dir
    subprocess.check_call(
        [mcp_python, '-m', 'scripts.agents.cli', 'init'],
        cwd=repo_root,
        env=env,
    )


async def _check_server(name, server_config, repo_root, agents_dir, timeout):
    server_env = server_config.get('env') or {}
    extra_env = {}
    if name == 'di-effect-agents':
        extra_env['AGENTS_DIR'] = agents_dir
    env = _build_env(server_env, extra_env)
    if name == 'di-effect-agents':
        _ensure_agents_layout(
            repo_root,
            server_config['command'],
            server_env.get('PYTHONPATH'),
            agents_dir,
        )
    server = StdioServerParameters(
        command=server_config['command'],
        args=server_config['args'],
        env=env,
        cwd=repo_root,
    )
    errlog_path = os.path.join(_smoke_dir(repo_root), 'mcp_smoke_{0}.log'.format(name))
    with open(errlog_path, 'w', encoding='utf-8') as errlog:
        async with stdio_client(server, errlog=errlog) as (read, write):
            async with ClientSession(read, write) as session:
                with anyio.fail_after(timeout):
                    await session.initialize()
                with anyio.fail_after(timeout):
                    tools = await session.list_tools()
                tool_names = [tool.name for tool in tools.tools]
                call = _tool_call_for(name)
                result = None
                if call:
                    tool_name, tool_args = call
                    with anyio.fail_after(timeout):
                        result = await session.call_tool(tool_name, tool_args)
                return {
                    'name': name,
                    'tool_names': tool_names,
                    'result': None if result is None else result.model_dump(),
                    'errlog': errlog_path,
                }


async def _run_smoke(config, repo_root, timeout, server_names):
    mcp_servers = config.get('mcpServers', {})
    if server_names:
        mcp_servers = {k: v for k, v in mcp_servers.items() if k in server_names}
    if not mcp_servers:
        raise SystemExit('No MCP servers configured; run tools.mcp.install first.')

    smoke_dir = _smoke_dir(repo_root)
    agents_dir = _agents_dir(repo_root)
    _ensure_dir(smoke_dir)
    _ensure_dir(agents_dir)
    results = []
    for name in sorted(mcp_servers):
        try:
            with anyio.fail_after(timeout * 2):
                payload = await _check_server(
                    name, mcp_servers[name], repo_root, agents_dir, timeout
                )
            payload['ok'] = True
            results.append(payload)
        except Exception as exc:
            results.append({'name': name, 'ok': False, 'error': str(exc)})
    print(json.dumps(results, indent=2), flush=True)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
