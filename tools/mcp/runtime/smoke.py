"""MCP smoke test helpers (STDIO)."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import ensure_output_dir
from scripts._shared._script_utils import repo_root
from scripts._shared._tooling import run_command

from .config import read_json
from .config import render_template
from .paths import template_path
from .venv import resolve_mcp_python

try:  # optional dependency
    import anyio
except ModuleNotFoundError:  # pragma: no cover
    anyio = None

try:  # optional dependency
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters
    from mcp.client.stdio import stdio_client
except ModuleNotFoundError:  # pragma: no cover
    ClientSession = None
    StdioServerParameters = None
    stdio_client = None

# ============================================================================
# Config
# ============================================================================

DEFAULT_TIMEOUT = 20

TOOL_CALLS = {
    'di-effect-ssot': ('ssot_paths', None),
    'di-effect-runbook': ('runbook_get', {'command': '`python -m tools.mcp.cli install`'}),
    'di-effect-agents': ('agents_doctor', {'json_lines': True}),
}

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_TIMEOUT',
    'resolve_config',
    'run_smoke_sync',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_config(
    *,
    repo_root_path: Optional[str],
    mcp_python: Optional[str],
    python_cmd: str,
    ensure_venv_flag: bool,
    config_path: Optional[str],
) -> Tuple[Dict[str, object], str, str]:
    """Resolve MCP config and repo root for smoke tests."""
    resolved_root = repo_root_path or ''
    config = None
    if config_path:
        config = _load_config_from_path(config_path)
        if not resolved_root:
            inferred = _infer_repo_root_from_config(config)
            if inferred:
                resolved_root = inferred
    if not resolved_root:
        resolved_root = str(repo_root())
    resolved_root = os.path.abspath(resolved_root)

    if config is None:
        resolved_python = resolve_mcp_python(
            resolved_root,
            mcp_python,
            python_cmd,
            ensure_venv_flag,
        )
        config = _load_config_from_template(resolved_root, resolved_python)
    else:
        resolved_python = mcp_python or python_cmd

    return config, resolved_root, resolved_python


def run_smoke_sync(
    config: Dict[str, object],
    repo_root_path: str,
    timeout: int,
    server_names: Optional[List[str]] = None,
) -> List[Dict[str, object]]:
    """Run the smoke test synchronously using anyio."""
    _require_mcp()
    return anyio.run(_run_smoke, config, repo_root_path, timeout, server_names)


# ============================================================================
# Helpers
# ============================================================================


def _require_mcp() -> None:
    """Ensure MCP client dependencies are available."""
    if (
        anyio is None
        or ClientSession is None
        or StdioServerParameters is None
        or stdio_client is None
    ):
        raise SystemExit('Missing dependency: install "mcp" to run MCP smoke tests.')


def _load_config_from_path(path: str) -> Dict[str, object]:
    """Load MCP config from a file path."""
    expanded = os.path.expanduser(path)
    if not os.path.exists(expanded):
        message = 'MCP config not found: {0}'.format(expanded)
        raise SystemExit(message)
    config = read_json(expanded)
    if config is None:
        message = 'MCP config empty: {0}'.format(expanded)
        raise SystemExit(message)
    if not isinstance(config, dict) or 'mcpServers' not in config:
        message = 'Invalid MCP config: {0}'.format(expanded)
        raise SystemExit(message)
    return config


def _load_config_from_template(repo_root_path: str, mcp_python: str) -> Dict[str, object]:
    """Load MCP config from the template under tools/mcp/templates."""
    path = template_path(Path(repo_root_path))
    if not path.exists():
        message = 'Template not found: {0}'.format(path)
        raise SystemExit(message)
    return render_template(path, repo_root_path, mcp_python)


def _infer_repo_root_from_config(config: Dict[str, object]) -> Optional[str]:
    """Infer repo root from MCP config server args."""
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


def _smoke_dir(root: str) -> Path:
    return Path(root) / 'var' / 'tools' / 'mcp' / 'smoke'


def _agents_dir(root: str) -> Path:
    return Path(root) / 'var' / 'tools' / 'mcp' / 'agents_smoke'


def _tool_call_for(name: str) -> Optional[Tuple[str, Optional[Dict[str, object]]]]:
    return TOOL_CALLS.get(name)


def _build_env(
    repo_root_path: str,
    server_env: Optional[Dict[str, str]],
    extra_env: Optional[Dict[str, str]] = None,
) -> Dict[str, str]:
    env = dict(os.environ)
    if server_env:
        env.update(server_env)
    if 'PYTHONPATH' not in env:
        env = apply_pythonpath(env=env, root=Path(repo_root_path))
    if extra_env:
        env.update(extra_env)
    env.setdefault('PYTHONFAULTHANDLER', '1')
    env.setdefault('PYTHONASYNCIODEBUG', '1')
    return env


def _ensure_agents_layout(
    repo_root_path: str, mcp_python: str, pythonpath: Optional[str], agents_dir: str
) -> None:
    env = apply_pythonpath(root=Path(repo_root_path))
    if pythonpath:
        env['PYTHONPATH'] = pythonpath
    env['AGENTS_DIR'] = agents_dir
    run_command(
        [mcp_python, '-m', 'scripts.agents.cli', 'init'],
        cwd=Path(repo_root_path),
        env=env,
        check=True,
    )


async def _check_server(
    name: str,
    server_config: Dict[str, object],
    repo_root_path: str,
    agents_dir: str,
    timeout: int,
) -> Dict[str, object]:
    server_env = server_config.get('env') or {}
    extra_env = {}
    if name == 'di-effect-agents':
        extra_env['AGENTS_DIR'] = agents_dir
    env = _build_env(repo_root_path, server_env, extra_env)
    if name == 'di-effect-agents':
        _ensure_agents_layout(
            repo_root_path,
            server_config['command'],
            server_env.get('PYTHONPATH'),
            agents_dir,
        )
    server = StdioServerParameters(
        command=server_config['command'],
        args=server_config['args'],
        env=env,
        cwd=repo_root_path,
    )
    smoke_root = ensure_output_dir(_smoke_dir(repo_root_path))
    errlog_path = smoke_root / 'mcp_smoke_{0}.log'.format(name)
    with errlog_path.open('w', encoding='utf-8') as errlog:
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
                    'errlog': str(errlog_path),
                }


async def _run_smoke(
    config: Dict[str, object],
    repo_root_path: str,
    timeout: int,
    server_names: Optional[List[str]] = None,
) -> List[Dict[str, object]]:
    mcp_servers = config.get('mcpServers', {})
    if server_names:
        mcp_servers = {k: v for k, v in mcp_servers.items() if k in server_names}
    if not mcp_servers:
        raise SystemExit('No MCP servers configured; run tools.mcp.cli install first.')

    ensure_output_dir(_smoke_dir(repo_root_path))
    agents_root = ensure_output_dir(_agents_dir(repo_root_path))
    results = []
    for name in sorted(mcp_servers):
        try:
            with anyio.fail_after(timeout * 2):
                payload = await _check_server(
                    name, mcp_servers[name], repo_root_path, str(agents_root), timeout
                )
            payload['ok'] = True
            results.append(payload)
        except Exception as exc:
            results.append({'name': name, 'ok': False, 'error': str(exc)})
    return results
