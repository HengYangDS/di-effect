"""MCP server for SSOT and rules lookups.

Responsibility: Wire SSOT MCP tools to the server runtime.
Usage: Run as an MCP server process for documentation and subject queries.
Boundary: Owns server lifecycle state; concrete tool behavior lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.mcp.servers.shared.checkout import activate_server_checkout
from di_effect_tooling.mcp.servers.shared.checkout import server_repo_paths_checkout_drift_payload
from di_effect_tooling.mcp.servers.shared.dependency import fastmcp
from di_effect_tooling.mcp.servers.shared.paths import build_repo_paths
from di_effect_tooling.mcp.servers.shared.runtime import run_cli_mcp_server_callback
from di_effect_tooling.mcp.servers.shared.runtime import run_cli_mcp_server_entrypoint
from di_effect_tooling.mcp.servers.shared.state import append_mcp_tool_invocation_event
from di_effect_tooling.mcp.servers.ssot_subjects import register_subject_closure_tools
from di_effect_tooling.mcp.servers.ssot_text import register_text_tools

if TYPE_CHECKING:
    from di_effect_tooling.mcp.servers.shared.model import RepoPaths

# ============================================================================
# Types and Constants
# ============================================================================

APP_NAME = 'di-effect-ssot'
MODULE_NAME = 'di_effect_tooling.mcp.servers.ssot'
_ACTIVE_ROOT_ENV = 'DI_EFFECT_MCP_SERVER_ACTIVE_ROOT'
mcp = fastmcp(APP_NAME)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='di-effect SSOT MCP server.', add_completion=False)


@app.callback(invoke_without_command=True)
def run(
    ctx: typer.Context,
    root: str | None = typer.Option(
        None,
        '--root',
        help='Repo root (default: auto-detected).',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    *,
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
# Private Helpers
# ============================================================================


def _activate_repo_paths(repo_paths: RepoPaths) -> None:
    global _SERVER_BOOT_CHECKOUT  # noqa: PLW0603
    global REPO_PATHS  # noqa: PLW0603
    REPO_PATHS = repo_paths
    _SERVER_BOOT_CHECKOUT = activate_server_checkout(REPO_PATHS, server_name=APP_NAME)


def _server_checkout_drift_block(action_label: str) -> dict[str, object] | None:
    return server_repo_paths_checkout_drift_payload(
        repo_paths=REPO_PATHS,
        boot_checkout=_SERVER_BOOT_CHECKOUT,
        action_label=action_label,
        server_name=APP_NAME,
    )


def _record_tool_invocation(
    tool: str,
    *,
    ok: bool,
    payload: dict[str, object] | None = None,
) -> None:
    append_mcp_tool_invocation_event(
        REPO_PATHS.root,
        server_name=APP_NAME,
        tool=tool,
        ok=ok,
        payload=payload,
    )


def _current_repo_paths() -> RepoPaths:
    return REPO_PATHS


def _current_checkout_drift_block(action_label: str) -> dict[str, object] | None:
    return _server_checkout_drift_block(action_label)


def _current_record_tool_invocation(
    tool: str,
    *,
    ok: bool,
    payload: dict[str, object] | None = None,
) -> None:
    _record_tool_invocation(tool, ok=ok, payload=payload)


# ============================================================================
# Module State
# ============================================================================

REPO_PATHS: RepoPaths = build_repo_paths()
_SERVER_BOOT_CHECKOUT: dict[str, str] = {}
_SSOT_TEXT_TOOLS = register_text_tools(
    mcp=mcp,
    repo_paths=_current_repo_paths,
    drift_block=_current_checkout_drift_block,
    record_tool_invocation=_current_record_tool_invocation,
)
_SSOT_SUBJECT_TOOLS = register_subject_closure_tools(
    mcp=mcp,
    repo_paths=_current_repo_paths,
    drift_block=_current_checkout_drift_block,
    record_tool_invocation=_current_record_tool_invocation,
)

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
