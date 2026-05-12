"""MCP server for runbook registry lookups.

Responsibility: Expose runbook registry search utilities via MCP tools.
Usage: Run as an MCP server process for runbook lookups.
Boundary: Reads local registry content only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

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
from di_effect_tooling.mcp.servers.shared.state import append_mcp_tool_invocation_event
from di_effect_tooling.repo.docs.governance.runbook_registry import load_runbook_cli_inventory

# ============================================================================
# Types and Constants
# ============================================================================

APP_NAME = 'di-effect-runbook'
MODULE_NAME = 'di_effect_tooling.mcp.servers.runbook'
_ACTIVE_ROOT_ENV = 'DI_EFFECT_MCP_SERVER_ACTIVE_ROOT'
mcp = fastmcp(APP_NAME)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='di-effect runbook MCP server.', add_completion=False)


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


@mcp.tool(name='runbook_search')
def runbook_search(query: str, limit: int = 10) -> Dict[str, object]:
    """Search the runbook registry for matching commands."""
    blocked = _server_checkout_drift_block('runbook_search')
    if blocked is not None:
        return blocked
    rows = load_runbook_cli_inventory(REPO_PATHS.runbook_registry)
    scored: List[Dict[str, object]] = []
    for row in rows:
        payload = _normalize_row(row)
        score = _match_score(
            '{} {} {} {}'.format(
                payload['command'],
                payload['purpose'],
                payload['example'],
                payload['source'],
            ),
            query,
        )
        if score <= 0:
            continue
        scored.append(
            {
                'command': payload['command'],
                'purpose': payload['purpose'],
                'example': payload['example'],
                'source': payload['source'],
                'score': score,
            }
        )
    scored.sort(key=lambda item: int(item.get('score', 0)), reverse=True)
    result: Dict[str, object] = {'query': query, 'limit': limit, 'results': scored[: max(1, limit)]}
    _record_tool_invocation(
        'runbook_search',
        ok=True,
        payload={'query': query, 'result_count': len(result['results'])},
    )
    return result


@mcp.tool(name='runbook_get')
def runbook_get(command: str) -> Dict[str, object]:
    """Get a specific command entry from the runbook registry."""
    blocked = _server_checkout_drift_block('runbook_get')
    if blocked is not None:
        return blocked
    rows = load_runbook_cli_inventory(REPO_PATHS.runbook_registry)
    for row in rows:
        payload = _normalize_row(row)
        if payload['command'] == command:
            found_result: Dict[str, object] = {'ok': True, **payload}
            _record_tool_invocation('runbook_get', ok=True, payload={'command': command})
            return found_result
    missing_result: Dict[str, object] = {'ok': False, 'error': f'Command not found: {command}'}
    _record_tool_invocation('runbook_get', ok=False, payload={'command': command})
    return missing_result


# ============================================================================
# Private Helpers
# ============================================================================


def _match_score(text: str, query: str) -> int:
    if not query:
        return 0
    text_lower = text.lower()
    query_lower = query.lower()
    if query_lower in text_lower:
        return 10 + text_lower.count(query_lower)
    tokens = re.split(r'\s+', query_lower)
    return sum(1 for token in tokens if token and token in text_lower)


def _normalize_row(row: Dict[str, str]) -> Dict[str, str]:
    command = str(row.get('command') or '')
    purpose = str(row.get('purpose') or '')
    source = str(row.get('source') or '')
    example = str(row.get('example') or '').strip() or command
    return {
        'command': command,
        'purpose': purpose,
        'example': example,
        'source': source,
    }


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


def _record_tool_invocation(
    tool: str,
    *,
    ok: bool,
    payload: Optional[Dict[str, object]] = None,
) -> None:
    append_mcp_tool_invocation_event(
        REPO_PATHS.root,
        server_name=APP_NAME,
        tool=tool,
        ok=ok,
        payload=payload,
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
