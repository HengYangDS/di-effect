"""MCP server exposing native OpenSpec command bridges.

Responsibility: Bridge MCP tool calls to native OpenSpec CLI.
Usage: Run as an MCP server process for spec authoring/validation workflows.
Boundary: Executes local subprocess commands only.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
import subprocess
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Union

from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.mcp.servers.shared.checkout import activate_server_checkout
from di_effect_tooling.mcp.servers.shared.checkout import server_repo_paths_checkout_drift_payload
from di_effect_tooling.mcp.servers.shared.dependency import fastmcp
from di_effect_tooling.mcp.servers.shared.model import RepoPaths
from di_effect_tooling.mcp.servers.shared.paths import build_repo_paths
from di_effect_tooling.mcp.servers.shared.runtime import run_cli_mcp_server_callback
from di_effect_tooling.mcp.servers.shared.runtime import run_cli_mcp_server_entrypoint
from di_effect_tooling.process.commands.discovery import resolve_local_openspec_command
from di_effect_tooling.process.commands.discovery import resolve_npx_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.reporting import build_command_payload
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.runtime.artifacts.writing.jsonl import append_jsonl_mapping_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath

# ============================================================================
# Types and Constants
# ============================================================================

APP_NAME = 'openspec'
DEFAULT_TIMEOUT_SECONDS = 120
DEFAULT_PROBE_REPORT = OPENSPEC_ARTIFACTS.toolchain_probe.named_report_json('mcp')
DEFAULT_EVENT_LOG = 'var/tools/mcp/events.jsonl'
MODULE_NAME = 'di_effect_tooling.mcp.servers.spec_native'
_ACTIVE_ROOT_ENV = 'DI_EFFECT_MCP_SERVER_ACTIVE_ROOT'
mcp = fastmcp(APP_NAME)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='di-effect native spec toolchain MCP server.', add_completion=False)


@app.callback(invoke_without_command=True)
def run(
    ctx: typer.Context,
    root: Optional[str] = typer.Option(
        None,
        '--root',
        help='Repo root (default: auto-detected).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    """Run the MCP server."""
    run_cli_mcp_server_callback(
        mcp=mcp,
        ctx=ctx,
        root=root,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        module_name=MODULE_NAME,
        module_file=Path(__file__),
        active_root_env=_ACTIVE_ROOT_ENV,
        activate_repo_paths=_activate_repo_paths,
    )


# ============================================================================
# Public API
# ============================================================================


@mcp.tool(name='openspec')
def openspec(
    args: Optional[Union[Sequence[str], str]] = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> Dict[str, object]:
    """Execute native OpenSpec CLI with local-first fallbacks."""
    blocked = _server_checkout_drift_block('openspec')
    if blocked is not None:
        return blocked
    return _run_openspec_command(args=args, timeout_seconds=timeout_seconds)


@mcp.tool(name='spec_bridge_status')
def spec_bridge_status() -> Dict[str, object]:
    """Return native spec toolchain bridge readiness without running commands."""
    blocked = _server_checkout_drift_block('spec_bridge_status')
    if blocked is not None:
        return blocked
    local_openspec = resolve_local_openspec_command()
    result: Dict[str, object] = {
        'repo_root': REPO_PATHS.root.as_posix(),
        'executables': {
            'openspec': local_openspec is not None,
            'npx': _resolve_openspec_npx_command() is not None,
        },
    }
    _append_tool_event(
        event='mcp_tool_invocation',
        payload={
            'tool': 'spec_bridge_status',
            'ok': True,
            'exit_code': 0,
            'command': ['spec_bridge_status'],
            'fallback_used': False,
        },
    )
    return result


@mcp.tool(name='spec_toolchain_probe')
def spec_toolchain_probe(
    report_json: str = DEFAULT_PROBE_REPORT,
    continue_on_failure: bool = True,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> Dict[str, object]:
    """Run repository-native OpenSpec readiness probe."""
    blocked = _server_checkout_drift_block('spec_toolchain_probe')
    if blocked is not None:
        return blocked
    command = build_required_command_plane_tool_command(
        'repo.openspec.check.toolchain-probe',
        '--report-json',
        str(report_json),
        '--continue-on-failure' if continue_on_failure else '--fail-fast',
    )
    return _run_command(
        tool='spec_toolchain_probe',
        command=command,
        timeout_seconds=timeout_seconds,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_openspec_command(
    *,
    args: Optional[Union[Sequence[str], str]],
    timeout_seconds: int,
) -> Dict[str, object]:
    argv = _normalize_args(args)
    candidates = _build_openspec_candidates(argv)
    return _run_candidates(
        tool='openspec',
        candidates=candidates,
        timeout_seconds=timeout_seconds,
    )


def _build_openspec_candidates(argv: Sequence[str]) -> List[List[str]]:
    candidates: List[List[str]] = []
    local_openspec = resolve_local_openspec_command()
    if local_openspec is not None:
        candidates.append([*local_openspec, *argv])
    npx_openspec = _resolve_openspec_npx_command()
    if npx_openspec is not None:
        candidates.append([*npx_openspec, *argv])
    return candidates


def _resolve_openspec_npx_command() -> Optional[Sequence[str]]:
    return resolve_npx_command(
        '@fission-ai/openspec',
        install_hint='Install Node.js/npm so npx is available on PATH.',
        required=False,
    )


def _normalize_args(args: Optional[Union[Sequence[str], str]]) -> List[str]:
    if args is None:
        return ['--help']
    if isinstance(args, str):
        try:
            parts = shlex.split(args)
        except ValueError:
            parts = [args]
        normalized = [str(item).strip() for item in parts if str(item).strip()]
        return normalized or ['--help']
    normalized = [str(item).strip() for item in args if str(item).strip()]
    return normalized or ['--help']


def _run_candidates(
    *,
    tool: str,
    candidates: Sequence[Sequence[str]],
    timeout_seconds: int,
) -> Dict[str, object]:
    errors: List[str] = []
    for index, candidate in enumerate(candidates):
        command = [str(part) for part in candidate if str(part).strip()]
        if not command:
            continue
        try:
            payload = _run_command(
                tool=tool,
                command=command,
                timeout_seconds=timeout_seconds,
                fallback_used=index > 0,
            )
            payload['candidate_count'] = len(candidates)
            return payload
        except OSError as exc:
            errors.append('{}: {}'.format(' '.join(command), exc))

    fallback = list(candidates[-1]) if candidates else []
    payload = build_command_payload(
        fallback,
        127,
        '',
        '\n'.join(errors),
        static_fields={
            'tool': tool,
            'fallback_used': True,
            'candidate_count': len(candidates),
            'cwd': REPO_PATHS.root.as_posix(),
        },
    )
    _append_tool_event(event='mcp_tool_invocation', payload=payload)
    return payload


def _run_command(
    *,
    tool: str,
    command: Sequence[str],
    timeout_seconds: int,
    fallback_used: bool = False,
) -> Dict[str, object]:
    env = apply_pythonpath(root=REPO_PATHS.root)
    result = run_command(
        list(command),
        cwd=REPO_PATHS.root,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
        timeout=max(1, int(timeout_seconds)),
    )
    stdout = command_stdout(result)
    stderr = command_stderr(result)
    payload = build_command_payload(
        command,
        command_exit_code(result),
        stdout,
        stderr,
        static_fields={
            'tool': tool,
            'fallback_used': bool(fallback_used),
            'cwd': REPO_PATHS.root.as_posix(),
        },
    )
    _append_tool_event(event='mcp_tool_invocation', payload=payload)
    return payload


def _append_tool_event(*, event: str, payload: Dict[str, object]) -> None:
    path = (REPO_PATHS.root / DEFAULT_EVENT_LOG).resolve()
    envelope: Dict[str, object] = {
        'event': event,
        'timestamp_utc': utc_now_iso(),
        'server': APP_NAME,
    }
    envelope.update(payload)
    try:
        append_jsonl_mapping_path(path, envelope)
    except OSError:
        return


def _activate_repo_paths(repo_paths: RepoPaths) -> None:
    global REPO_PATHS  # noqa: PLW0603
    global _SERVER_BOOT_CHECKOUT  # noqa: PLW0603
    REPO_PATHS = repo_paths
    _SERVER_BOOT_CHECKOUT = activate_server_checkout(REPO_PATHS, server_name=APP_NAME)


def _server_checkout_drift_block(action_label: str) -> Optional[Dict[str, object]]:
    return server_repo_paths_checkout_drift_payload(
        repo_paths=REPO_PATHS,
        boot_checkout=_SERVER_BOOT_CHECKOUT,
        action_label=action_label,
        server_name=APP_NAME,
    )


# ============================================================================
# Module State
# ============================================================================

REPO_PATHS = build_repo_paths()  # type: RepoPaths
_SERVER_BOOT_CHECKOUT = {}  # type: Dict[str, str]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_cli_mcp_server_entrypoint(
        app,
        module_name=MODULE_NAME,
        module_file=Path(__file__),
        active_root_env=_ACTIVE_ROOT_ENV,
    )


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
