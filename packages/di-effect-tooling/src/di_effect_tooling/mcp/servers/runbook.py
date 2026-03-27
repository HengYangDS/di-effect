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
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from typing_extensions import Protocol

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.servers.shared import bootstrap_repo_paths
from di_effect_tooling.mcp.servers.shared import build_repo_paths
from di_effect_tooling.mcp.servers.shared import fastmcp
from di_effect_tooling.mcp.servers.shared import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'run',
    'runbook_search',
    'runbook_get',
    'main',
]

# ============================================================================
# Types and Constants
# ============================================================================

APP_NAME = 'di-effect-runbook'
_MIN_RUNBOOK_COLUMNS = 3


class _MCPRuntimeProtocol(Protocol):
    """Minimal protocol surface needed by this module.

    Attributes:
        run (Any): MCP runtime start callable.
        tool (Any): MCP tool-decorator factory.
    """

    run: Any
    tool: Any


# ============================================================================
# CLI
# ============================================================================

mcp = cast(_MCPRuntimeProtocol, fastmcp(APP_NAME))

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
    """Run the MCP server.

    Args:
        ctx (typer.Context): Typer context.
        root (Optional[str]): Repo root override.
        config_path (Optional[str]): Config path override.
        config_section (Optional[str]): Config section override.
        log_json (bool): Whether to emit JSON logs.
    """
    global REPO_PATHS  # noqa: PLW0603
    resolved_root = root or str(REPO_PATHS.root)
    REPO_PATHS = bootstrap_repo_paths(
        ctx,
        resolved_root,
        config_path,
        config_section,
        log_json,
        Path(__file__),
    )
    mcp.run()


# ============================================================================
# Public API
# ============================================================================


@mcp.tool(name='runbook_search')
def runbook_search(query: str, limit: int = 10) -> Dict[str, object]:
    """Search the runbook registry for matching commands.

    Args:
        query (str): Search query.
        limit (int): Max results to return.

    Returns:
        Dict[str, object]: Search results payload.
    """
    rows = _load_cli_inventory()
    scored: List[Dict[str, object]] = []
    for row in rows:
        score = _match_score(f'{row["command"]} {row["purpose"]} {row["source"]}', query)
        if score <= 0:
            continue
        scored.append(
            {
                'command': row['command'],
                'purpose': row['purpose'],
                'source': row['source'],
                'score': score,
            }
        )
    scored.sort(key=_score_sort_key, reverse=True)
    return {'query': query, 'limit': limit, 'results': scored[: max(1, limit)]}


@mcp.tool(name='runbook_get')
def runbook_get(command: str) -> Dict[str, object]:
    """Get a specific command entry from the runbook registry.

    Args:
        command (str): Command name.

    Returns:
        Dict[str, object]: Lookup result payload.
    """
    rows = _load_cli_inventory()
    for row in rows:
        if row['command'] == command:
            return {'ok': True, **row}
    return {'ok': False, 'error': f'Command not found: {command}'}


# ============================================================================
# Helpers
# ============================================================================


def _load_cli_inventory() -> List[Dict[str, str]]:
    """Parse runbook registry table into rows.

    Returns:
        List[Dict[str, str]]: Parsed command entries.
    """
    path = REPO_PATHS.runbook_registry
    if not path.exists():
        return []
    text = read_text(path)
    start = '<!-- CLI-INVENTORY:START -->'
    end = '<!-- CLI-INVENTORY:END -->'
    if start not in text or end not in text:
        return []
    block = text.split(start, 1)[1].split(end, 1)[0]
    lines = [line.strip() for line in block.splitlines() if line.strip().startswith('|')]
    rows: List[Dict[str, str]] = []
    for line in lines[2:]:
        parts = [part.strip() for part in line.strip('|').split('|')]
        if len(parts) < _MIN_RUNBOOK_COLUMNS:
            continue
        rows.append({'command': parts[0], 'purpose': parts[1], 'source': parts[2]})
    return rows


def _match_score(text: str, query: str) -> int:
    """Score text against a query for simple ranking.

    Args:
        text (str): Target text.
        query (str): Search query.

    Returns:
        int: Match score.
    """
    if not query:
        return 0
    text_lower = text.lower()
    query_lower = query.lower()
    if query_lower in text_lower:
        return 10 + text_lower.count(query_lower)
    tokens = re.split(r'\s+', query_lower)
    return sum(1 for token in tokens if token and token in text_lower)


def _score_sort_key(item: Dict[str, object]) -> int:
    """Return sort key for scored results.

    Args:
        item (Dict[str, object]): Scored item.

    Returns:
        int: Score value.
    """
    return _coerce_int(item.get('score'))


def _coerce_int(value: object) -> int:
    """Coerce a value to int for scoring.

    Args:
        value (object): Value to coerce.

    Returns:
        int: Coerced integer (0 on failure).
    """
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.isdigit():
            return int(stripped)
    return 0


# ============================================================================
# Module State
# ============================================================================

REPO_PATHS = build_repo_paths()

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
