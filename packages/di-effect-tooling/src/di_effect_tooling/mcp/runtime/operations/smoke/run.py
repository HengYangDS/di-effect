"""MCP smoke test helpers (STDIO).

Responsibility: Run MCP smoke tests and resolve config for MCP servers.
Usage: Call run_smoke_sync in MCP CLI tooling.
Boundary: Executes local processes only; no external network access.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import json
import os
import re
import sys
from collections.abc import Mapping
from pathlib import Path
from re import Match
from subprocess import SubprocessError
from typing import Any
from typing import cast

from attrs import frozen

import di_effect_tooling.mcp.runtime.operations.smoke.diagnostics as smoke_diagnostics
from di_effect_stdlib.io.text import open_text
from di_effect_tooling.mcp.runtime.configuration.payload.payloads import read_json
from di_effect_tooling.mcp.runtime.configuration.payload.templates import render_template_text
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.model import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.host.venv import resolve_mcp_python
from di_effect_tooling.mcp.runtime.operations.smoke.config_python import infer_python_from_config
from di_effect_tooling.mcp.runtime.templating.templates import load_template_text
from di_effect_tooling.process.commands.argv import build_control_plane_cli_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.env.files import merge_process_env
from di_effect_tooling.repo.layout.spec import RepoLayout
from di_effect_tooling.repo.layout.spec import load_repo_layout
from di_effect_tooling.repo.paths.output import ensure_output_dir
from di_effect_tooling.repo.paths.state.tools import resolve_tools_state_subdir
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root as resolve_checkout_root

# ============================================================================
# Types and Constants
# ============================================================================

_ENV_VAR_PATTERN = re.compile(
    r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)|%([A-Za-z_][A-Za-z0-9_]*)%'
)

# ============================================================================
# Public API
# ============================================================================


def resolve_config(
    *,
    repo_root_path: str | None,
    mcp_python: str | None,
    python_cmd: str,
    ensure_venv_flag: bool,
    config_path: str | None,
    layout: RepoLayout | None = None,
    spec: McpRuntimeSpec | None = None,
) -> tuple[dict[str, object], str, str]:
    """Resolve MCP config and repo root for smoke tests."""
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
    resolved_root = str(Path(resolved_root).resolve())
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
        resolved_python = (
            mcp_python or infer_python_from_config(config, root=Path(resolved_root)) or python_cmd
        )

    return config, resolved_root, resolved_python


def run_smoke_sync(
    config: dict[str, object],
    repo_root_path: str,
    timeout: int,
    server_names: list[str] | None = None,
    *,
    layout: RepoLayout | None = None,
    spec: McpRuntimeSpec | None = None,
) -> list[dict[str, object]]:
    """Run the smoke test synchronously using anyio."""
    runtime = _require_mcp()
    result = runtime.anyio.run(
        _run_smoke,
        config,
        repo_root_path,
        timeout,
        server_names,
        layout,
        spec,
        runtime,
    )
    return cast(list[dict[str, object]], result)


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _McpRuntimeDeps:
    anyio: Any
    client_session: Any
    stdio_server_parameters: Any
    stdio_client: Any


def _require_mcp() -> _McpRuntimeDeps:
    try:
        anyio_module = importlib.import_module('anyio')
        session_module = importlib.import_module('mcp.client.session')
        stdio_module = importlib.import_module('mcp.client.stdio')
    except ModuleNotFoundError as exc:
        raise SystemExit(_missing_mcp_dependency_message(exc)) from exc
    client_session = getattr(session_module, 'ClientSession', None)
    stdio_server_parameters = getattr(stdio_module, 'StdioServerParameters', None)
    stdio_client = getattr(stdio_module, 'stdio_client', None)
    if client_session is None or stdio_server_parameters is None or stdio_client is None:
        raise SystemExit(_missing_mcp_runtime_shape_message())
    return _McpRuntimeDeps(
        anyio=anyio_module,
        client_session=client_session,
        stdio_server_parameters=stdio_server_parameters,
        stdio_client=stdio_client,
    )


def _missing_mcp_dependency_message(exc: ModuleNotFoundError) -> str:
    missing_name = str(getattr(exc, 'name', '') or '').strip() or '(unknown)'
    return (
        'Missing dependency: install "mcp" to run MCP smoke tests '
        f'(python={sys.executable}, missing={missing_name}).'
    )


def _missing_mcp_runtime_shape_message() -> str:
    return (
        'Missing dependency: installed "mcp" does not expose the required smoke client API '
        f'(python={sys.executable}).'
    )


def _load_config_from_path(path: str) -> dict[str, object]:
    expanded = Path(path).expanduser()
    if not Path(expanded).exists():
        message = f'MCP config not found: {expanded}'
        raise SystemExit(message)
    try:
        config = read_json(expanded)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if config is None:
        message = f'MCP config empty: {expanded}'
        raise SystemExit(message)
    if not isinstance(config, dict) or 'mcpServers' not in config:
        message = f'Invalid MCP config: {expanded}'
        raise SystemExit(message)
    return config


def _load_config_from_template(repo_root_path: str, mcp_python: str) -> dict[str, object]:
    try:
        template = load_template_text()
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    return render_template_text(template, repo_root_path, mcp_python)


def _infer_repo_root_from_config(config: dict[str, object]) -> str | None:
    servers = config.get('mcpServers')
    if not isinstance(servers, dict):
        return None
    server_payloads = cast(dict[str, object], servers)
    for server in server_payloads.values():
        if not isinstance(server, dict):
            continue
        server_mapping = cast(dict[str, object], server)
        args = server_mapping.get('args')
        if isinstance(args, list):
            for idx, arg in enumerate(args):
                if arg == '--root' and idx + 1 < len(args):
                    candidate = args[idx + 1]
                    if isinstance(candidate, str) and candidate:
                        return candidate
        cwd = server_mapping.get('cwd')
        if isinstance(cwd, str) and cwd:
            return cwd
    return None


def _current_checkout_root() -> str | None:
    candidate = resolve_checkout_root(Path.cwd())
    if _looks_like_checkout_root(candidate):
        return str(candidate)
    return None


def _looks_like_checkout_root(path: Path) -> bool:
    return (
        path.is_dir()
        and (path / '.git').exists()
        and (path / 'pyproject.toml').is_file()
        and (path / 'packages').is_dir()
        and (path / '.config' / 'tooling').is_dir()
    )


def _resolve_layout(repo_root_path: str, layout: RepoLayout | None) -> RepoLayout:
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


def _control_plane_dir(root: str, layout: RepoLayout) -> Path:
    return (
        resolve_tools_state_subdir(
            Path(root),
            'mcp',
            var_dirname=layout.var_dirname,
            tools_dirname=layout.tools_state_dirname,
        )
        / 'control_plane_smoke'
    )


def _tool_call_for(
    name: str,
    tool_calls: Mapping[str, tuple[str, dict[str, object] | None]],
) -> tuple[str, dict[str, object] | None] | None:
    if name not in tool_calls:
        return None
    return tool_calls[name]


def _flatten_exception_group(exc: BaseException) -> tuple[BaseException, ...]:
    nested = getattr(exc, 'exceptions', None)
    if not isinstance(nested, tuple):
        return (exc,)
    flattened: list[BaseException] = []
    for item in nested:
        if isinstance(item, BaseException):
            flattened.extend(_flatten_exception_group(item))
    return tuple(flattened)


def _is_ignorable_stdio_shutdown_error(
    exc: BaseException,
    *,
    runtime: _McpRuntimeDeps | None = None,
) -> bool:
    runtime_deps = runtime or _require_mcp()
    broken_resource_error = getattr(runtime_deps.anyio, 'BrokenResourceError', None)
    if not isinstance(broken_resource_error, type):
        return False
    leaves = _flatten_exception_group(exc)
    return bool(leaves) and all(isinstance(item, broken_resource_error) for item in leaves)


def _build_env(
    repo_root_path: str,
    server_env: dict[str, str] | None,
    extra_env: dict[str, str] | None = None,
    *,
    layout: RepoLayout | None = None,
) -> dict[str, str]:
    env = merge_process_env(server_env)
    if 'PYTHONPATH' not in env:
        env = apply_pythonpath(env=env, root=Path(repo_root_path), layout=layout)
    return merge_process_env(
        extra_env,
        defaults={
            'PYTHONFAULTHANDLER': '1',
            'PYTHONASYNCIODEBUG': '1',
        },
        source_env=env,
    )


def _normalize_env(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    normalized: dict[str, str] = {}
    for key, raw in value.items():
        if raw is None:
            continue
        normalized[str(key)] = _expand_env_value(str(raw))
    return normalized


def _normalize_argv(value: list[str]) -> list[str]:
    return [_expand_env_value(item) for item in value]


def _expand_env_value(value: str) -> str:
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


def _require_str_field(mapping: dict[str, object], key: str) -> str:
    value = _require_mapping_key(mapping, key)
    if not isinstance(value, str) or not value:
        msg = f'MCP server config missing or invalid: {key}'
        raise SystemExit(msg)
    return value


def _require_list_str_field(mapping: dict[str, object], key: str) -> list[str]:
    value = _require_mapping_key(mapping, key)
    if not isinstance(value, list) or not value or not all(isinstance(item, str) for item in value):
        msg = f'MCP server config missing or invalid: {key}'
        raise SystemExit(msg)
    return cast(list[str], value)


def _require_mapping_key(mapping: dict[str, object], key: str) -> object:
    if key not in mapping:
        msg = f'MCP server config missing required field: {key}'
        raise SystemExit(msg)
    return mapping[key]


def _ensure_control_plane_layout(
    repo_root_path: str,
    mcp_python: str,
    pythonpath: str | None,
    control_plane_dir: str,
    *,
    layout: RepoLayout | None = None,
) -> None:
    if (Path(control_plane_dir) / 'board.md').is_file():
        return
    env = apply_pythonpath(root=Path(repo_root_path), layout=layout)
    if pythonpath:
        env['PYTHONPATH'] = pythonpath
    env['CONTROL_PLANE_RUNTIME_DIR'] = control_plane_dir
    run_command(
        build_control_plane_cli_command('sync', python_executable=mcp_python),
        cwd=Path(repo_root_path),
        env=env,
        check=True,
    )


async def _check_server(
    name: str,
    server_config: dict[str, object],
    repo_root_path: str,
    control_plane_dir: str,
    timeout: int,
    tool_calls: dict[str, tuple[str, dict[str, object] | None]],
    *,
    layout: RepoLayout | None = None,
    runtime: _McpRuntimeDeps | None = None,
) -> dict[str, object]:
    runtime_deps = runtime or _require_mcp()
    command = _expand_env_value(_require_str_field(server_config, 'command'))
    args = _normalize_argv(_require_list_str_field(server_config, 'args'))
    raw_env = server_config.get('env')
    server_env = _normalize_env(raw_env)
    extra_env = {}
    if name == 'di-effect-control-plane':
        extra_env['CONTROL_PLANE_RUNTIME_DIR'] = control_plane_dir
    env = _build_env(repo_root_path, server_env, extra_env, layout=layout)
    if name == 'di-effect-control-plane':
        pythonpath = server_env.get('PYTHONPATH')
        _ensure_control_plane_layout(
            repo_root_path,
            command,
            pythonpath,
            control_plane_dir,
            layout=layout,
        )
    server = runtime_deps.stdio_server_parameters(
        command=command,
        args=args,
        env=env,
        cwd=repo_root_path,
    )
    smoke_root = ensure_output_dir(
        _smoke_dir(repo_root_path, _resolve_layout(repo_root_path, layout))
    )
    errlog_path = smoke_root / (f'mcp_smoke_{name}.log')
    payload: dict[str, object] | None = None
    phase = 'startup'
    try:
        with open_text(errlog_path, mode='w', encoding='utf-8', newline='\n') as errlog:
            phase = 'stdio_client'
            async with runtime_deps.stdio_client(server, errlog=errlog) as (read, write):
                phase = 'client_session'
                async with runtime_deps.client_session(read, write) as session:
                    phase = f'initialize after {timeout}s'
                    with runtime_deps.anyio.fail_after(timeout):
                        await session.initialize()
                    phase = f'list_tools after {timeout}s'
                    with runtime_deps.anyio.fail_after(timeout):
                        tools = await session.list_tools()
                    tool_names = [tool.name for tool in tools.tools]
                    call = _tool_call_for(name, tool_calls)
                    result = None
                    result_payload = None
                    tool_error = False
                    if call:
                        tool_name, tool_args = call
                        call_timeout = _tool_call_timeout(tool_args, timeout)
                        phase = f'call_tool {tool_name} after {call_timeout}s'
                        with runtime_deps.anyio.fail_after(call_timeout):
                            result = await session.call_tool(tool_name, tool_args)
                        if result is not None:
                            result_payload = result.model_dump()
                            tool_error = bool(getattr(result, 'isError', False))
                            if _tool_result_reports_failure(result_payload):
                                tool_error = True
                    payload = {
                        'name': name,
                        'tool_names': tool_names,
                        'result': result_payload,
                        'tool_error': tool_error,
                        'errlog': str(errlog_path),
                    }
    except BaseException as exc:
        if payload is not None and _is_ignorable_stdio_shutdown_error(exc, runtime=runtime_deps):
            return payload
        diagnostic = _timeout_failure_detail(name, phase, exc, errlog_path)
        diagnostic = diagnostic or smoke_diagnostics.diagnose_smoke_failure(
            name=name,
            exc=exc,
            errlog_path=errlog_path,
        )
        raise RuntimeError(diagnostic) from exc
    if payload is None:
        raise RuntimeError('MCP smoke completed without returning a payload.')
    return payload


async def _run_smoke(
    config: dict[str, object],
    repo_root_path: str,
    timeout: int,
    server_names: list[str] | None = None,
    layout: RepoLayout | None = None,
    spec: McpRuntimeSpec | None = None,
    runtime: _McpRuntimeDeps | None = None,
) -> list[dict[str, object]]:
    runtime_deps = runtime or _require_mcp()
    mcp_servers = _resolve_mcp_servers(config, server_names)
    layout_value = _resolve_layout(repo_root_path, layout)
    tool_calls = _resolve_tool_calls(spec)
    ensure_output_dir(_smoke_dir(repo_root_path, layout_value))
    control_plane_root = ensure_output_dir(_control_plane_dir(repo_root_path, layout_value))
    return await _collect_smoke_results(
        mcp_servers=mcp_servers,
        repo_root_path=repo_root_path,
        control_plane_root=str(control_plane_root),
        timeout=timeout,
        tool_calls=tool_calls,
        layout=layout_value,
        runtime=runtime_deps,
    )


def _resolve_mcp_servers(
    config: dict[str, object],
    server_names: list[str] | None,
) -> dict[str, dict[str, object]]:
    raw_servers = config.get('mcpServers')
    if not isinstance(raw_servers, dict):
        raise SystemExit('MCP config must define mcpServers as an object.')
    mcp_servers: dict[str, dict[str, object]] = {}
    for name, payload in raw_servers.items():
        if not isinstance(name, str) or not name.strip():
            raise SystemExit('MCP config server names must be non-empty strings.')
        if not isinstance(payload, dict):
            raise SystemExit('MCP config server payloads must be objects.')
        mcp_servers[name] = cast(dict[str, object], payload)
    if server_names:
        missing_names = [name for name in server_names if name not in mcp_servers]
        if missing_names:
            requested = ', '.join(missing_names)
            available = ', '.join(sorted(mcp_servers)) or '(none)'
            message = f'Requested MCP servers not configured: {requested}. Available: {available}.'
            raise SystemExit(message)
        mcp_servers = {
            name: payload for name, payload in mcp_servers.items() if name in server_names
        }
    if not mcp_servers:
        raise SystemExit(
            'No MCP servers configured; run di-effect workspace mcp sync-local-clients first.'
        )
    return mcp_servers


async def _collect_smoke_results(
    *,
    mcp_servers: dict[str, dict[str, object]],
    repo_root_path: str,
    control_plane_root: str,
    timeout: int,
    tool_calls: dict[str, tuple[str, dict[str, object] | None]],
    layout: RepoLayout,
    runtime: _McpRuntimeDeps,
) -> list[dict[str, object]]:
    ordered_names = sorted(mcp_servers)
    results_by_name: dict[str, dict[str, object]] = {}

    async def _run_one(server_name: str) -> None:
        results_by_name[server_name] = await _run_smoke_server(
            server_name=server_name,
            server_config=mcp_servers[server_name],
            repo_root_path=repo_root_path,
            control_plane_root=control_plane_root,
            timeout=timeout,
            tool_calls=tool_calls,
            layout=layout,
            runtime=runtime,
        )

    async with runtime.anyio.create_task_group() as task_group:
        for name in ordered_names:
            task_group.start_soon(_run_one, name)

    return [results_by_name[name] for name in ordered_names]


async def _run_smoke_server(
    *,
    server_name: str,
    server_config: dict[str, object],
    repo_root_path: str,
    control_plane_root: str,
    timeout: int,
    tool_calls: dict[str, tuple[str, dict[str, object] | None]],
    layout: RepoLayout,
    runtime: _McpRuntimeDeps,
) -> dict[str, object]:
    try:
        with runtime.anyio.fail_after(_server_smoke_timeout(server_name, tool_calls, timeout)):
            payload = await _check_server(
                server_name,
                server_config,
                repo_root_path,
                control_plane_root,
                timeout,
                tool_calls,
                layout=layout,
                runtime=runtime,
            )
        if 'tool_error' not in payload or not isinstance(payload['tool_error'], bool):
            raise SystemExit('MCP smoke payload missing boolean tool_error field.')
        payload['ok'] = not payload['tool_error']
        return payload
    except (OSError, RuntimeError, SubprocessError, TimeoutError) as exc:
        return {'name': server_name, 'ok': False, 'error': str(exc)}


def _tool_result_reports_failure(payload: Mapping[str, object]) -> bool:
    structured = payload.get('structuredContent') or payload.get('structured_content')
    if isinstance(structured, dict):
        structured_payload = cast(Mapping[str, object], structured)
        if structured_payload.get('ok') is False:
            return True
    content = payload.get('content')
    if not isinstance(content, list):
        return False
    return any(_content_item_reports_failure(item) for item in content)


def _content_item_reports_failure(item: object) -> bool:
    if not isinstance(item, dict):
        return False
    content_item = cast(Mapping[str, object], item)
    return _json_object(content_item.get('text')).get('ok') is False


def _json_object(value: object) -> Mapping[str, object]:
    if not isinstance(value, str):
        return {}
    try:
        parsed = json.loads(value)
    except ValueError:
        return {}
    return cast(Mapping[str, object], parsed) if isinstance(parsed, dict) else {}


def _resolve_tool_calls(
    spec: McpRuntimeSpec | None,
) -> dict[str, tuple[str, dict[str, object] | None]]:
    if spec is None or not spec.smoke_tool_calls:
        return {}
    return {
        server_name: (tool_name, tool_args)
        for server_name, tool_name, tool_args in spec.smoke_tool_calls
    }


def _tool_call_timeout(tool_args: Mapping[str, object] | None, default_timeout: int) -> int:
    values: list[int] = [max(1, default_timeout)]
    if isinstance(tool_args, Mapping):
        parsed_timeout = _positive_int(tool_args.get('timeout_seconds'))
        if parsed_timeout is not None:
            values.append(parsed_timeout)
    return max(values)


def _server_smoke_timeout(
    server_name: str,
    tool_calls: Mapping[str, tuple[str, dict[str, object] | None]],
    default_timeout: int,
) -> int:
    phase_timeout = max(1, default_timeout)
    call = _tool_call_for(server_name, tool_calls)
    if call is None:
        return phase_timeout * 2
    _tool_name, tool_args = call
    return (phase_timeout * 2) + _tool_call_timeout(tool_args, phase_timeout)


def _positive_int(value: object) -> int | None:
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, (str, bytes, bytearray, float)):
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return None
    else:
        return None
    return parsed if parsed > 0 else None


def _timeout_failure_detail(
    name: str,
    phase: str,
    exc: BaseException,
    errlog_path: Path,
) -> str:
    leaves = _flatten_exception_group(exc)
    if not any(isinstance(item, TimeoutError) for item in leaves):
        return ''
    phase_detail = phase.strip() or 'unknown phase'
    return f'{name} MCP smoke timed out during {phase_detail}. Inspect {errlog_path}.'
