"""Workspace MCP smoke command surface.

Responsibility: expose the repo-local MCP smoke workflow through the command plane.
Usage: invoke via ``di-effect workspace mcp smoke``.
Boundary: CLI binding, result reporting, and smoke evidence recording only.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import os
import sys
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.loading import load_mcp_runtime_spec
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.model import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.host.venv import resolve_mcp_python
from di_effect_tooling.mcp.runtime.operations.smoke.run import resolve_config
from di_effect_tooling.mcp.runtime.operations.smoke.run import run_smoke_sync
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.reporting import parse_json_text
from di_effect_tooling.process.commands.results.reporting import tail_text
from di_effect_tooling.repo.layout.spec import RepoLayout
from di_effect_tooling.repo.layout.spec import load_repo_layout
from di_effect_tooling.repo.paths.state.venv import resolve_venv_path
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.jsonl import append_jsonl_mapping_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_AI_MCP_CONFIG = '.ai/mcp/mcp.json'
DEFAULT_PYTHON = 'python'
DEFAULT_TIMEOUT_SECONDS = 20
_IN_MCP_VENV_ENV = 'DI_EFFECT_MCP_SMOKE_IN_VENV'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run repo-local MCP smoke tests.', add_completion=False)

MCP_CONFIG_OPTION = typer.Option(
    None,
    '--mcp-config',
    help='MCP config JSON path. Use .ai/mcp/mcp.json for repo-local client smoke.',
)

USE_AI_CONFIG_OPTION = false_option(
    '--use-ai-config',
    help='Use the repo-local AI MCP config path (.ai/mcp/mcp.json).',
)

PYTHON_OPTION = typer.Option(
    DEFAULT_PYTHON,
    '--python',
    help='Python interpreter used to create or resolve the MCP venv.',
)

MCP_PYTHON_OPTION = typer.Option(
    None,
    '--mcp-python',
    help='Explicit MCP server Python interpreter.',
)

ENSURE_VENV_OPTION = false_option(
    '--ensure-venv',
    help='Create and verify the repo-local MCP venv when missing.',
)

SERVER_OPTION = typer.Option(
    None,
    '--servers',
    '--server',
    help='MCP server name to smoke. Repeat or use comma-separated values.',
)

TIMEOUT_OPTION = typer.Option(
    None,
    '--timeout',
    help='Per-operation MCP smoke timeout in seconds.',
)

REPO_ROOT_OPTION = typer.Option(
    None,
    '--repo-root',
    help='Repository root override. Defaults to the current checkout root.',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    mcp_config: str | None = MCP_CONFIG_OPTION,
    *,
    use_ai_config: bool = USE_AI_CONFIG_OPTION,
    python_cmd: str = PYTHON_OPTION,
    mcp_python: str | None = MCP_PYTHON_OPTION,
    ensure_venv_flag: bool = ENSURE_VENV_OPTION,
    servers: list[str] | None = SERVER_OPTION,
    timeout_seconds: int | None = TIMEOUT_OPTION,
    repo_root_path: str | None = REPO_ROOT_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run MCP smoke tests and record service evidence."""
    return run_local_prepared_command(locals(), runner=_run_mcp_smoke)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_mcp_smoke(args: RuntimeNamespace) -> int:
    root = _resolve_root(str(getattr(args, 'repo_root_path', '') or ''))
    layout = load_repo_layout(root=root)
    spec = load_mcp_runtime_spec(root=root)
    config_path = _resolve_config_path(
        str(getattr(args, 'mcp_config', '') or ''),
        use_ai_config=bool(getattr(args, 'use_ai_config', False)),
    )
    server_names = _effective_server_names(getattr(args, 'servers', None), spec=spec)
    timeout = _timeout_seconds(getattr(args, 'timeout_seconds', None), spec.default_timeout)
    python_cmd = str(getattr(args, 'python_cmd', '') or DEFAULT_PYTHON)
    ensure_venv = bool(getattr(args, 'ensure_venv_flag', False))
    mcp_python = _resolve_client_mcp_python(
        args,
        root=root,
        python_cmd=python_cmd,
        layout=layout,
        spec=spec,
    )
    config, resolved_root, resolved_python = resolve_config(
        repo_root_path=str(root),
        mcp_python=mcp_python,
        python_cmd=python_cmd,
        ensure_venv_flag=ensure_venv,
        config_path=config_path,
        layout=layout,
        spec=spec,
    )
    if _should_reexec_in_mcp_venv(
        resolved_python,
        ensure_venv=ensure_venv,
        root=root,
        layout=layout,
    ):
        _emit_reexec_summary(resolved_python)
        return _run_in_mcp_venv(
            args,
            root=root,
            config_path=config_path,
            resolved_python=resolved_python,
            server_names=server_names,
            timeout=timeout,
        )
    results = run_smoke_sync(
        config,
        resolved_root,
        timeout,
        list(server_names) if server_names else None,
        layout=layout,
        spec=spec,
    )
    _append_smoke_event(root, results)
    failed = _failed_servers(results)
    _emit_summary(
        results,
        failed=failed,
        config_path=config_path or '(rendered template)',
        python_path=resolved_python,
    )
    return 1 if failed else 0


def _resolve_root(raw_root: str) -> Path:
    token = raw_root.strip()
    if not token:
        return repo_root()
    return Path(token).expanduser().resolve()


def _resolve_config_path(raw_config: str, *, use_ai_config: bool) -> str | None:
    token = raw_config.strip()
    if token:
        return token
    if use_ai_config:
        return DEFAULT_AI_MCP_CONFIG
    return None


def _server_names(raw_values: object) -> tuple[str, ...]:
    names: list[str] = []
    if isinstance(raw_values, str):
        values: Iterable[object] = (raw_values,)
    elif isinstance(raw_values, Sequence):
        values = raw_values
    else:
        values = ()
    for value in values:
        for part in str(value or '').replace(',', ' ').split():
            name = part.strip()
            if name and name not in names:
                names.append(name)
    return tuple(names)


def _effective_server_names(raw_values: object, *, spec: McpRuntimeSpec) -> tuple[str, ...]:
    explicit = _server_names(raw_values)
    if explicit:
        return explicit
    names: list[str] = []
    for value in getattr(spec, 'default_server_names', ()) or ():
        name = str(value or '').strip()
        if name and name not in names:
            names.append(name)
    return tuple(names)


def _timeout_seconds(raw_timeout: object, default_timeout: object) -> int:
    for value in (raw_timeout, default_timeout, DEFAULT_TIMEOUT_SECONDS):
        parsed = _positive_int(value)
        if parsed is None:
            continue
        if parsed > 0:
            return parsed
    return DEFAULT_TIMEOUT_SECONDS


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


def _resolve_client_mcp_python(
    args: RuntimeNamespace,
    *,
    root: Path,
    python_cmd: str,
    layout: RepoLayout,
    spec: McpRuntimeSpec,
) -> str | None:
    explicit = getattr(args, 'mcp_python', None)
    if explicit:
        return str(explicit)
    if not bool(getattr(args, 'ensure_venv_flag', False)):
        return None
    existing = _existing_mcp_python(root, layout=layout)
    if existing is not None:
        return existing
    return resolve_mcp_python(
        str(root),
        None,
        python_cmd,
        ensure_venv_flag=True,
        layout=layout,
        spec=spec,
    )


def _existing_mcp_python(root: Path, *, layout: RepoLayout) -> str | None:
    venv_path = resolve_venv_path(
        root,
        'mcp',
        var_dirname=layout.var_dirname,
        venv_dirname=layout.venv_dirname,
    )
    candidate = venv_path / (
        'Scripts/python.exe' if sys.platform.startswith('win') else 'bin/python'
    )
    if not candidate.exists():
        return None
    if not _candidate_has_smoke_runtime(candidate):
        return None
    return str(candidate)


def _candidate_has_smoke_runtime(candidate: Path) -> bool:
    result = run_command(
        [
            str(candidate),
            '-c',
            'import anyio; '
            'import mcp.client.session; '
            'import mcp.client.stdio; '
            'import di_effect_tooling.mcp.runtime.operations.smoke_command',
        ],
        capture_output=True,
        check=False,
    )
    return command_ok(result)


def _should_reexec_in_mcp_venv(
    resolved_python: str,
    *,
    ensure_venv: bool,
    root: Path,
    layout: RepoLayout,
) -> bool:
    if os.environ.get(_IN_MCP_VENV_ENV) == '1':
        return False
    resolved = Path(str(resolved_python or '')).expanduser()
    if not resolved.exists():
        return False
    resolved_path = resolved.absolute()
    current_path = Path(sys.executable).expanduser().absolute()
    is_repo_mcp_python = _is_repo_mcp_venv_python(resolved_path, root=root, layout=layout)
    if resolved_path == current_path:
        return False
    if is_repo_mcp_python and (ensure_venv or not _current_process_has_mcp_runtime()):
        return True
    return not _current_process_has_mcp_runtime()


def _is_repo_mcp_venv_python(candidate: Path, *, root: Path, layout: RepoLayout) -> bool:
    venv_path = resolve_venv_path(
        root,
        'mcp',
        var_dirname=layout.var_dirname,
        venv_dirname=layout.venv_dirname,
    )
    expected = venv_path / (
        'Scripts/python.exe' if sys.platform.startswith('win') else 'bin/python'
    )
    return candidate.expanduser().absolute() == expected.expanduser().absolute()


def _current_process_has_mcp_runtime() -> bool:
    try:
        return all(
            importlib.util.find_spec(module_name) is not None
            for module_name in (
                'anyio',
                'mcp',
                'mcp.client.session',
                'mcp.client.stdio',
            )
        )
    except (ModuleNotFoundError, ValueError):
        return False


def _run_in_mcp_venv(
    args: RuntimeNamespace,
    *,
    root: Path,
    config_path: str | None,
    resolved_python: str,
    server_names: Sequence[str],
    timeout: int,
) -> int:
    command = build_required_command_plane_module_command(
        'di_effect_tooling.mcp.runtime.operations.smoke_command',
        '--repo-root',
        str(root),
        '--python',
        str(getattr(args, 'python_cmd', '') or DEFAULT_PYTHON),
        '--mcp-python',
        resolved_python,
        '--timeout',
        str(timeout),
    )
    if config_path:
        command.extend(['--mcp-config', config_path])
    for server_name in server_names:
        command.extend(['--servers', server_name])
    env = apply_pythonpath(env=dict(os.environ), root=root)
    env['DI_EFFECT_PYTHON'] = resolved_python
    env['DI_EFFECT_ALLOW_EXTERNAL_PYTHON'] = '1'
    env[_IN_MCP_VENV_ENV] = '1'
    result = run_command(command, cwd=root, env=env, check=False)
    return command_exit_code(result)


def _emit_reexec_summary(resolved_python: str) -> None:
    emit_line(f'MCP smoke client re-exec: python={resolved_python}')


def _failed_servers(results: Sequence[Mapping[str, object]]) -> tuple[str, ...]:
    failed: list[str] = []
    for result in results:
        if bool(result.get('ok')):
            continue
        name = str(result.get('name') or '').strip()
        if name:
            failed.append(name)
    return tuple(failed)


def _append_smoke_event(root: Path, results: Sequence[Mapping[str, object]]) -> None:
    servers = tuple(
        str(result.get('name') or '').strip()
        for result in results
        if str(result.get('name') or '').strip()
    )
    failed = _failed_servers(results)
    payload: dict[str, object] = {
        'event': 'mcp_smoke',
        'timestamp_utc': utc_now_iso(),
        'ok': not failed,
        'servers': servers,
        'failed_servers': failed,
        'results': tuple(_compact_smoke_result(result) for result in results),
    }
    try:
        append_jsonl_mapping_path(
            root / 'var' / 'tools' / 'mcp' / 'events.jsonl',
            payload,
            ensure_parent=True,
        )
    except OSError:
        return


def _compact_smoke_result(result: Mapping[str, object]) -> dict[str, object]:
    """Return a compact smoke result for the event log, omitting large tool output."""
    compact: dict[str, object] = {}
    for key in ('name', 'ok', 'errlog', 'error', 'tools'):
        if key in result:
            compact[key] = result[key]
    return compact


def _emit_summary(
    results: Sequence[Mapping[str, object]],
    *,
    failed: Sequence[str],
    config_path: str,
    python_path: str,
) -> None:
    for result in results:
        name = str(result.get('name') or '(unknown)').strip()
        status = 'pass' if bool(result.get('ok')) else 'fail'
        emit_line(f'MCP smoke {name}: {status}')
        if status == 'fail':
            detail = _failure_detail(result)
            if detail:
                emit_line(f'MCP smoke {name} detail: {detail}')
    servers = ','.join(str(result.get('name') or '').strip() for result in results) or '-'
    emit_line(
        'MCP smoke summary: status={} servers={} config={} python={}'.format(
            'fail' if failed else 'pass',
            servers,
            config_path,
            python_path,
        )
    )


def _failure_detail(result: Mapping[str, object]) -> str:
    error = tail_text(str(result.get('error') or ''), max_lines=8, max_chars=800)
    if error:
        return error
    payload = _tool_result_payload(result.get('result'))
    if payload:
        detail = _command_payload_detail(payload)
        if detail:
            return detail
    errlog = str(result.get('errlog') or '').strip()
    return f'Inspect {errlog}.' if errlog else ''


def _tool_result_payload(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping):
        return {}
    result_mapping = cast('Mapping[str, object]', value)
    for key in ('structuredContent', 'structured_content'):
        structured = result_mapping.get(key)
        if isinstance(structured, Mapping):
            return dict(cast('Mapping[str, object]', structured))
    content = result_mapping.get('content')
    if not isinstance(content, list):
        return {}
    for item in content:
        if not isinstance(item, Mapping):
            continue
        content_item = cast('Mapping[str, object]', item)
        parsed = parse_json_text(str(content_item.get('text') or ''))
        if isinstance(parsed, Mapping):
            return dict(cast('Mapping[str, object]', parsed))
    return {}


def _command_payload_detail(payload: Mapping[str, object]) -> str:
    parts: list[str] = []
    if 'exit_code' in payload:
        parts.append(f'exit_code={payload["exit_code"]}')
    command = _compact_command(payload.get('command'))
    if command:
        parts.append(f'command={command}')
    stderr = tail_text(str(payload.get('stderr') or ''), max_lines=8, max_chars=800)
    stdout = tail_text(str(payload.get('stdout') or ''), max_lines=8, max_chars=800)
    if stderr:
        parts.append(f'stderr={stderr}')
    elif stdout:
        parts.append(f'stdout={stdout}')
    return '; '.join(parts)


def _compact_command(value: object) -> str:
    if isinstance(value, list):
        command = ' '.join(str(part) for part in value if str(part).strip())
    else:
        command = str(value or '')
    return tail_text(command, max_lines=1, max_chars=300)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
