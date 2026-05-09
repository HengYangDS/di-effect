"""MCP server callback runtime orchestration.

Responsibility: normalize CLI callback arguments, resolve repo paths, and start the MCP runtime.
Usage: server modules call run_cli_mcp_server() from their Typer callbacks.
Boundary: callback orchestration only; checkout drift and module rerouting live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import cast

from typing_extensions import Protocol

from di_effect_tooling.cli.runtime_support.command import prepare_callback_args
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args
from di_effect_tooling.cli.runtime_support.entrypoint import run_app
from di_effect_tooling.mcp.servers.shared.dependency import FastMCPServer
from di_effect_tooling.mcp.servers.shared.model import RepoPaths
from di_effect_tooling.mcp.servers.shared.paths import build_repo_paths
from di_effect_tooling.mcp.servers.shared.routing import parse_repo_root_option
from di_effect_tooling.mcp.servers.shared.routing import route_callback_current_checkout
from di_effect_tooling.mcp.servers.shared.routing import route_module_current_checkout
from di_effect_tooling.repo.env.files import merge_process_env

# ============================================================================
# Public API
# ============================================================================


def run_cli_mcp_server(
    *,
    mcp: FastMCPServer,
    ctx: object,
    root: Optional[str],
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
    script_path: Path,
    activate_repo_paths: Optional[Callable[[RepoPaths], None]] = None,
) -> RepoPaths:
    """Resolve repo paths for one CLI callback, then start the MCP runtime."""
    repo_paths = _resolve_cli_repo_paths(
        ctx=ctx,
        root=root,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=script_path,
    )
    if activate_repo_paths is not None:
        activate_repo_paths(repo_paths)
    mcp.run()
    return repo_paths


def run_cli_mcp_server_callback(
    *,
    mcp: FastMCPServer,
    ctx: object,
    root: Optional[str],
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
    module_name: str,
    module_file: Path,
    active_root_env: str,
    activate_repo_paths: Optional[Callable[[RepoPaths], None]] = None,
) -> RepoPaths:
    """Reroute one server callback when needed, then start the MCP runtime."""
    args = cast(_MCPCallbackArgs, prepare_callback_args(locals(), script_path=module_file))
    route_callback_current_checkout(
        module_name,
        module_file,
        active_root_env=active_root_env,
        explicit_root=args.root,
    )
    return run_cli_mcp_server(
        mcp=mcp,
        ctx=ctx,
        root=args.root,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=module_file,
        activate_repo_paths=activate_repo_paths,
    )


def run_cli_mcp_server_entrypoint(
    app: object,
    *,
    module_name: str,
    module_file: Path,
    active_root_env: str,
) -> int:
    """Route one server module entrypoint and dispatch the Typer app."""
    reroute_exit = route_module_current_checkout(
        module_name,
        module_file,
        active_root_env=active_root_env,
        explicit_root=parse_repo_root_option(sys.argv[1:]),
    )
    if reroute_exit is not None:
        return reroute_exit
    return run_app(app)


def ensure_env(env: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
    """Merge environment overrides into a new env mapping."""
    return merge_process_env(env)


# ============================================================================
# Private Helpers
# ============================================================================


class _MCPCallbackArgs(Protocol):
    """Prepared MCP callback argument shape used by server runtime routing."""

    root: Optional[str]


def _resolve_cli_repo_paths(
    ctx: object,
    root: Optional[str],
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
    script_path: Path,
) -> RepoPaths:
    args = cast(
        _MCPCallbackArgs,
        prepare_callback_args(
            locals(),
            script_path=script_path,
            prepare_args=prepare_cli_args,
            exclude=('script_path',),
        ),
    )
    return build_repo_paths(Path(args.root) if args.root else None)
