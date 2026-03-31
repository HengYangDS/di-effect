"""MCP smoke test helpers (STDIO).

Responsibility: Run MCP smoke tests and resolve config for MCP servers.
Usage: Call run_smoke_sync in MCP CLI tooling.
Boundary: Executes local processes only; no external network access.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import os
import re
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Match
from typing import Optional
from typing import Tuple
from typing import cast

import di_effect_tooling.mcp.runtime.smoke_diagnostics
from di_effect_tooling.mcp.runtime.config import read_json
from di_effect_tooling.mcp.runtime.config import render_template_text
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.templates import load_template_text
from di_effect_tooling.mcp.runtime.venv import resolve_mcp_python
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.layout_spec import RepoLayout
from di_effect_tooling.repo.layout_spec import load_repo_layout
from di_effect_tooling.repo.paths.output import ensure_output_dir
from di_effect_tooling.repo.paths.tools_state import resolve_tools_state_subdir
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.root import resolve_repo_root as resolve_checkout_root

anyio: Any = None
ClientSession: Any = None
StdioServerParameters: Any = None
stdio_client: Any = None

DEFAULT_TOOL_CALLS: Dict[str, Tuple[str, Optional[Dict[str, object]]]] = {
    'di-effect-ssot': ('ssot_paths', None),
    'di-effect-runbook': ('runbook_get', {'command': '`python -m di_effect_tooling.mcp`'}),
    'di-effect-agents': ('agents_doctor', {'json_lines': True}),
    'openspec': ('spec_bridge_status', None),
}
_TOOL_CALL_TIMEOUT_GRACE_SECONDS = 5
_ENV_VAR_PATTERN = re.compile(
    r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)|%([A-Za-z_][A-Za-z0-9_]*)%'
)
diagnose_smoke_failure = di_effect_tooling.mcp.runtime.smoke_diagnostics.diagnose_smoke_failure
_smoke_failure_hint_from_errlog = (
    di_effect_tooling.mcp.runtime.smoke_diagnostics._smoke_failure_hint_from_errlog
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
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
    layout: Optional[RepoLayout] = None,
    spec: Optional[McpRuntimeSpec] = None,
) -> Tuple[Dict[str, object], str, str]:
    """Resolve MCP config and repo root for smoke tests.

    Args:
        repo_root_path (Optional[str]): Repository root override.
        mcp_python (Optional[str]): Explicit MCP python interpreter.
        python_cmd (str): Python interpreter for MCP venv creation.
        ensure_venv_flag (bool): Create MCP venv when missing.
        config_path (Optional[str]): MCP config path override.
        layout (Optional[RepoLayout]): Repo layout override.
        spec (Optional[McpRuntimeSpec]): MCP runtime spec override.

    Returns:
        Tuple[Dict[str, object], str, str]: Config payload, repo root, and python path.
    """
    resolved_root = repo_root_path or _current_checkout_root() or ''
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
    layout_value = _resolve_layout(resolved_root, layout)

    if config is None:
        resolved_python = resolve_mcp_python(
            resolved_root,
            mcp_python,
            python_cmd,
            ensure_venv_flag,
            layout=layout_value,
            spec=spec,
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
    *,
    layout: Optional[RepoLayout] = None,
    spec: Optional[McpRuntimeSpec] = None,
) -> List[Dict[str, object]]:
    """Run the smoke test synchronously using anyio.

    Args:
        config (Dict[str, object]): MCP config payload.
        repo_root_path (str): Repository root path.
        timeout (int): Timeout per server (seconds).
        server_names (Optional[List[str]]): Optional server name filter.
        layout (Optional[RepoLayout]): Repo layout override.
        spec (Optional[McpRuntimeSpec]): Runtime spec override for smoke probe calls.

    Returns:
        List[Dict[str, object]]: Smoke test results per server.
    """
    _require_mcp()
    result = anyio.run(_run_smoke, config, repo_root_path, timeout, server_names, layout, spec)
    return cast(List[Dict[str, object]], result)


# ============================================================================
# Private Helpers
# ============================================================================


def _require_mcp() -> None:
    """Ensure MCP client dependencies are available.

    Raises:
        SystemExit: If MCP client dependencies are missing.
    """
    global anyio  # noqa: PLW0603
    global ClientSession  # noqa: PLW0603
    global StdioServerParameters  # noqa: PLW0603
    global stdio_client  # noqa: PLW0603
    if (
        anyio is not None
        and ClientSession is not None
        and StdioServerParameters is not None
        and stdio_client is not None
    ):
        return
    try:
        anyio = importlib.import_module('anyio')
        session_module = importlib.import_module('mcp.client.session')
        stdio_module = importlib.import_module('mcp.client.stdio')
    except ModuleNotFoundError as exc:
        raise SystemExit('Missing dependency: install "mcp" to run MCP smoke tests.') from exc
    ClientSession = getattr(session_module, 'ClientSession', None)
    StdioServerParameters = getattr(stdio_module, 'StdioServerParameters', None)
    stdio_client = getattr(stdio_module, 'stdio_client', None)
    if ClientSession is None or StdioServerParameters is None or stdio_client is None:
        raise SystemExit('Missing dependency: install "mcp" to run MCP smoke tests.')


def _load_config_from_path(path: str) -> Dict[str, object]:
    """Load MCP config from a file path.

    Args:
        path (str): Config file path.

    Returns:
        Dict[str, object]: MCP config payload.

    Raises:
        SystemExit: If the config path is missing, empty, or invalid.
    """
    expanded = os.path.expanduser(path)
    if not os.path.exists(expanded):
        message = 'MCP config not found: %s' % expanded
        raise SystemExit(message)
    try:
        config = read_json(expanded)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if config is None:
        message = 'MCP config empty: %s' % expanded
        raise SystemExit(message)
    if not isinstance(config, dict) or 'mcpServers' not in config:
        message = 'Invalid MCP config: %s' % expanded
        raise SystemExit(message)
    return config


def _load_config_from_template(repo_root_path: str, mcp_python: str) -> Dict[str, object]:
    """Load MCP config from the packaged template.

    Args:
        repo_root_path (str): Repository root path.
        mcp_python (str): MCP python interpreter path.

    Returns:
        Dict[str, object]: MCP config payload.

    Raises:
        SystemExit: If the template cannot be loaded.
    """
    try:
        template = load_template_text()
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    return render_template_text(template, repo_root_path, mcp_python)


def _infer_repo_root_from_config(config: Dict[str, object]) -> Optional[str]:
    """Infer repo root from MCP config server args.

    Args:
        config (Dict[str, object]): MCP config payload.

    Returns:
        Optional[str]: Inferred repo root path.
    """
    servers = config.get('mcpServers')
    if not isinstance(servers, dict):
        return None
    for server in servers.values():
        if not isinstance(server, dict):
            continue
        args = server.get('args')
        if isinstance(args, list):
            for idx, arg in enumerate(args):
                if arg == '--root' and idx + 1 < len(args):
                    candidate = args[idx + 1]
                    if isinstance(candidate, str) and candidate:
                        return candidate
        cwd = server.get('cwd')
        if isinstance(cwd, str) and cwd:
            return cwd
    return None


def _current_checkout_root() -> Optional[str]:
    """Return the active checkout root when running inside a repo checkout.

    Returns:
        Optional[str]: Current checkout root path, or None outside a checkout.
    """
    candidate = resolve_checkout_root(Path.cwd())
    if _looks_like_checkout_root(candidate):
        return str(candidate)
    return None


def _looks_like_checkout_root(path: Path) -> bool:
    """Return whether one path looks like a concrete repo checkout root.

    Args:
        path (Path): Candidate repository root path.

    Returns:
        bool: True when the path looks like a real checkout root.
    """
    return (
        path.is_dir()
        and (path / '.git').exists()
        and (path / 'pyproject.toml').is_file()
        and (path / 'packages').is_dir()
        and (path / '.config' / 'tooling').is_dir()
    )


def _resolve_layout(repo_root_path: str, layout: Optional[RepoLayout]) -> RepoLayout:
    """Resolve layout overrides for a repo root.

    Args:
        repo_root_path (str): Repository root path.
        layout (Optional[RepoLayout]): Layout override.

    Returns:
        RepoLayout: Resolved layout.
    """
    if layout is not None:
        return layout
    return load_repo_layout(root=Path(repo_root_path))


def _smoke_dir(root: str, layout: RepoLayout) -> Path:
    return (
        resolve_tools_state_subdir(
            Path(root),
            'mcp',
            var_dirname=layout.var_dirname,
            tools_dirname=layout.tools_state_dirname,
        )
        / 'smoke'
    )


def _agents_dir(root: str, layout: RepoLayout) -> Path:
    return (
        resolve_tools_state_subdir(
            Path(root),
            'mcp',
            var_dirname=layout.var_dirname,
            tools_dirname=layout.tools_state_dirname,
        )
        / 'agents_smoke'
    )


def _tool_call_for(
    name: str,
    tool_calls: Dict[str, Tuple[str, Optional[Dict[str, object]]]],
) -> Optional[Tuple[str, Optional[Dict[str, object]]]]:
    if name not in tool_calls:
        return None
    return tool_calls[name]


def _resolve_tool_call_timeout(timeout: int, tool_args: Optional[Dict[str, object]]) -> int:
    """Resolve the client-side timeout budget for one tool call."""
    call_timeout = max(1, int(timeout))
    if not tool_args:
        return call_timeout
    raw_timeout = tool_args.get('timeout_seconds')
    if isinstance(raw_timeout, bool) or not isinstance(raw_timeout, int) or raw_timeout <= 0:
        return call_timeout
    return max(call_timeout, int(raw_timeout) + _TOOL_CALL_TIMEOUT_GRACE_SECONDS)


def _resolve_check_server_timeout(
    timeout: int,
    tool_call: Optional[Tuple[str, Optional[Dict[str, object]]]],
) -> int:
    """Resolve the outer timeout budget for one server smoke check."""
    call_timeout = max(1, int(timeout))
    if tool_call is not None:
        _, tool_args = tool_call
        call_timeout = _resolve_tool_call_timeout(timeout, tool_args)
    return max(timeout * 2, timeout + call_timeout)


def _smoke_error_text(exc: BaseException) -> str:
    """Render one stable error string for structured smoke results.

    Args:
        exc (BaseException): Exception raised by one server smoke task.

    Returns:
        str: Human-facing error detail.
    """
    detail = str(exc).strip()
    if detail:
        return detail
    code = getattr(exc, 'code', None)
    if code is not None:
        rendered = str(code).strip()
        if rendered:
            return rendered
    return exc.__class__.__name__


def _flatten_exception_group(exc: BaseException) -> Tuple[BaseException, ...]:
    """Flatten nested exception groups into leaf exceptions.

    Args:
        exc (BaseException): Exception or exception group.

    Returns:
        Tuple[BaseException, ...]: Leaf exceptions in traversal order.
    """
    nested = getattr(exc, 'exceptions', None)
    if not isinstance(nested, tuple):
        return (exc,)
    flattened: List[BaseException] = []
    for item in nested:
        if isinstance(item, BaseException):
            flattened.extend(_flatten_exception_group(item))
    return tuple(flattened)


def _is_ignorable_stdio_shutdown_error(exc: BaseException) -> bool:
    """Return whether an MCP stdio shutdown error is safe to ignore.

    Some Node-backed MCP servers complete initialize/list-tools successfully but surface
    ``BrokenResourceError`` during stdio teardown. That close-path noise should not convert a
    successful smoke handshake into a false failure.

    Args:
        exc (BaseException): Exception raised while leaving the stdio client context.

    Returns:
        bool: ``True`` when the exception group only contains broken-resource leaves.
    """
    broken_resource_error = getattr(anyio, 'BrokenResourceError', None)
    if not isinstance(broken_resource_error, type):
        return False
    leaves = _flatten_exception_group(exc)
    return bool(leaves) and all(isinstance(item, broken_resource_error) for item in leaves)


def _build_env(
    repo_root_path: str,
    server_env: Optional[Dict[str, str]],
    extra_env: Optional[Dict[str, str]] = None,
    *,
    layout: Optional[RepoLayout] = None,
) -> Dict[str, str]:
    env = dict(os.environ)
    if server_env:
        env.update(server_env)
    if 'PYTHONPATH' not in env:
        env = apply_pythonpath(env=env, root=Path(repo_root_path), layout=layout)
    if extra_env:
        env.update(extra_env)
    env.setdefault('PYTHONFAULTHANDLER', '1')
    env.setdefault('PYTHONASYNCIODEBUG', '1')
    return env


def _normalize_env(value: object) -> Dict[str, str]:
    if not isinstance(value, dict):
        return {}
    normalized: Dict[str, str] = {}
    for key, raw in value.items():
        if raw is None:
            continue
        normalized[str(key)] = _expand_env_value(str(raw))
    return normalized


def _normalize_argv(value: List[str]) -> List[str]:
    """Expand env placeholders for command and argument values.

    Args:
        value (List[str]): Command or argument values to normalize.

    Returns:
        List[str]: Values with environment placeholders expanded.
    """
    return [_expand_env_value(item) for item in value]


def _expand_env_value(value: str) -> str:
    """Expand env placeholders in a value.

    Supports ``${NAME}``, ``$NAME``, and ``%NAME%`` forms. Unresolved placeholders are preserved.

    Args:
        value (str): Raw env string.

    Returns:
        str: Expanded env string.
    """
    if not value:
        return value

    def _replace(match: Match[str]) -> str:
        groups = match.groups()
        name = groups[0] or groups[1] or groups[2]
        if not name:
            return match.group(0)
        expanded = os.environ.get(name)
        if expanded is None:
            return match.group(0)
        return expanded

    return _ENV_VAR_PATTERN.sub(_replace, value)


def _require_str_field(mapping: Dict[str, object], key: str) -> str:
    value = _require_mapping_key(mapping, key)
    if not isinstance(value, str) or not value:
        raise SystemExit('MCP server config missing or invalid: %s' % key)
    return value


def _require_list_str_field(mapping: Dict[str, object], key: str) -> List[str]:
    value = _require_mapping_key(mapping, key)
    if not isinstance(value, list) or not value or not all(isinstance(item, str) for item in value):
        raise SystemExit('MCP server config missing or invalid: %s' % key)
    return value


def _require_mapping_key(mapping: Dict[str, object], key: str) -> object:
    if key not in mapping:
        raise SystemExit('MCP server config missing required field: %s' % key)
    return mapping[key]


def _ensure_agents_layout(
    repo_root_path: str,
    mcp_python: str,
    pythonpath: Optional[str],
    agents_dir: str,
    *,
    layout: Optional[RepoLayout] = None,
) -> None:
    env = apply_pythonpath(root=Path(repo_root_path), layout=layout)
    if pythonpath:
        env['PYTHONPATH'] = pythonpath
    env['AGENTS_DIR'] = agents_dir
    run_command(
        [mcp_python, '-m', 'di_effect_cli.agents.cli', 'init'],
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
    tool_calls: Dict[str, Tuple[str, Optional[Dict[str, object]]]],
    *,
    layout: Optional[RepoLayout] = None,
) -> Dict[str, object]:
    command = _expand_env_value(_require_str_field(server_config, 'command'))
    args = _normalize_argv(_require_list_str_field(server_config, 'args'))
    raw_env = server_config.get('env')
    server_env = _normalize_env(raw_env)
    extra_env = {}
    if name == 'di-effect-agents':
        extra_env['AGENTS_DIR'] = agents_dir
    env = _build_env(repo_root_path, server_env, extra_env, layout=layout)
    if name == 'di-effect-agents':
        pythonpath = server_env.get('PYTHONPATH')
        _ensure_agents_layout(
            repo_root_path,
            command,
            pythonpath,
            agents_dir,
            layout=layout,
        )
    server = StdioServerParameters(
        command=command,
        args=args,
        env=env,
        cwd=repo_root_path,
    )
    smoke_root = ensure_output_dir(
        _smoke_dir(repo_root_path, _resolve_layout(repo_root_path, layout))
    )
    errlog_path = smoke_root / ('mcp_smoke_%s.log' % name)
    payload: Optional[Dict[str, object]] = None
    try:
        with errlog_path.open('w', encoding='utf-8') as errlog:
            async with stdio_client(server, errlog=errlog) as (read, write):
                async with ClientSession(read, write) as session:
                    with anyio.fail_after(timeout):
                        await session.initialize()
                    with anyio.fail_after(timeout):
                        tools = await session.list_tools()
                    tool_names = [tool.name for tool in tools.tools]
                    call = _tool_call_for(name, tool_calls)
                    result = None
                    tool_error = False
                    if call:
                        tool_name, tool_args = call
                        with anyio.fail_after(_resolve_tool_call_timeout(timeout, tool_args)):
                            result = await session.call_tool(tool_name, tool_args)
                        if result is not None:
                            tool_error = bool(getattr(result, 'isError', False))
                    payload = {
                        'name': name,
                        'tool_names': tool_names,
                        'result': None if result is None else result.model_dump(),
                        'tool_error': tool_error,
                        'errlog': str(errlog_path),
                    }
    except BaseException as exc:
        if payload is not None and _is_ignorable_stdio_shutdown_error(exc):
            return payload
        diagnostic = diagnose_smoke_failure(name=name, exc=exc, errlog_path=errlog_path)
        raise RuntimeError(diagnostic) from exc
    if payload is None:
        raise RuntimeError('MCP smoke completed without returning a payload.')
    return payload


async def _run_smoke(  # noqa: C901
    config: Dict[str, object],
    repo_root_path: str,
    timeout: int,
    server_names: Optional[List[str]] = None,
    layout: Optional[RepoLayout] = None,
    spec: Optional[McpRuntimeSpec] = None,
) -> List[Dict[str, object]]:
    if 'mcpServers' not in config:
        raise SystemExit('MCP config must define mcpServers as an object.')
    raw_servers = config['mcpServers']
    if not isinstance(raw_servers, dict):
        raise SystemExit('MCP config must define mcpServers as an object.')
    mcp_servers: Dict[str, Dict[str, object]] = {}
    for name, payload in raw_servers.items():
        if not isinstance(name, str) or not name.strip():
            raise SystemExit('MCP config server names must be non-empty strings.')
        if not isinstance(payload, dict):
            raise SystemExit('MCP config server payloads must be objects.')
        mcp_servers[name] = payload
    if server_names:
        missing_names = [name for name in server_names if name not in mcp_servers]
        if missing_names:
            requested = ', '.join(missing_names)
            available = ', '.join(sorted(mcp_servers)) or '(none)'
            message = f'Requested MCP servers not configured: {requested}. Available: {available}.'
            raise SystemExit(message)
        mcp_servers = {k: v for k, v in mcp_servers.items() if k in server_names}
    if not mcp_servers:
        raise SystemExit('No MCP servers configured; run di_effect_tooling.mcp install first.')

    layout_value = _resolve_layout(repo_root_path, layout)
    tool_calls = _resolve_tool_calls(spec)
    ensure_output_dir(_smoke_dir(repo_root_path, layout_value))
    agents_root = ensure_output_dir(_agents_dir(repo_root_path, layout_value))
    ordered_names = sorted(mcp_servers)
    results_by_name: Dict[str, Dict[str, object]] = {}

    async def _run_one(server_name: str) -> None:
        try:
            tool_call = _tool_call_for(server_name, tool_calls)
            with anyio.fail_after(_resolve_check_server_timeout(timeout, tool_call)):
                payload = await _check_server(
                    server_name,
                    mcp_servers[server_name],
                    repo_root_path,
                    str(agents_root),
                    timeout,
                    tool_calls,
                    layout=layout_value,
                )
            if 'tool_error' not in payload or not isinstance(payload['tool_error'], bool):
                raise SystemExit('MCP smoke payload missing boolean tool_error field.')
            payload['ok'] = not payload['tool_error']
            results_by_name[server_name] = payload
        except BaseException as exc:
            if isinstance(exc, KeyboardInterrupt):
                raise
            results_by_name[server_name] = {
                'name': server_name,
                'ok': False,
                'error': _smoke_error_text(exc),
            }

    async with anyio.create_task_group() as task_group:
        for name in ordered_names:
            task_group.start_soon(_run_one, name)

    return [results_by_name[name] for name in ordered_names]


def _resolve_tool_calls(
    spec: Optional[McpRuntimeSpec],
) -> Dict[str, Tuple[str, Optional[Dict[str, object]]]]:
    """Resolve smoke tool calls from defaults and optional runtime spec overrides.

    Args:
        spec (Optional[McpRuntimeSpec]): Runtime spec override.

    Returns:
        Dict[str, Tuple[str, Optional[Dict[str, object]]]]: Server probe mapping.
    """
    resolved = dict(DEFAULT_TOOL_CALLS)
    if spec is None or not spec.smoke_tool_calls:
        return resolved
    for server_name, tool_name, tool_args in spec.smoke_tool_calls:
        resolved[server_name] = (tool_name, tool_args)
    return resolved
