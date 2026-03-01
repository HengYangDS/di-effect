"""MCP server for runbook registry lookups.

Responsibility: Expose runbook registry search utilities via MCP tools.
Usage: Run as an MCP server process for runbook lookups.
Boundary: Reads local registry content only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from _shared import _bootstrap_repo_paths  # noqa: E402
from _shared import _build_repo_paths  # noqa: E402
from _shared import _fastmcp  # noqa: E402
from _shared import _find_repo_root  # noqa: E402
from _shared import _read_text  # noqa: E402

# ============================================================================
# Config
# ============================================================================

APP_NAME = 'di-effect-runbook'
REPO_PATHS = _build_repo_paths(_find_repo_root(Path(__file__).resolve()))

mcp = _fastmcp(APP_NAME)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='di-effect runbook MCP server.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(
        str(REPO_PATHS.root),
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
        root (str): Repo root override.
        config_path (Optional[str]): Config path override.
        config_section (Optional[str]): Config section override.
        log_json (bool): Whether to emit JSON logs.
    """
    global REPO_PATHS  # noqa: PLW0603
    args = SimpleNamespace(root=root)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = args.root
    REPO_PATHS = _bootstrap_repo_paths(
        ctx,
        root,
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
def _runbook_search(query: str, limit: int = 10) -> Dict[str, object]:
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
        row_with_score = dict(row)
        row_with_score['score'] = score
        scored.append(row_with_score)
    scored.sort(key=lambda item: item['score'], reverse=True)
    return {'query': query, 'limit': limit, 'results': scored[: max(1, limit)]}


@mcp.tool(name='runbook_get')
def _runbook_get(command: str) -> Dict[str, object]:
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
    path = REPO_PATHS.runbook_registry
    if not path.exists():
        return []
    text = _read_text(path)
    start = '<!-- CLI-INVENTORY:START -->'
    end = '<!-- CLI-INVENTORY:END -->'
    if start not in text or end not in text:
        return []
    block = text.split(start, 1)[1].split(end, 1)[0]
    lines = [line.strip() for line in block.splitlines() if line.strip().startswith('|')]
    rows: List[Dict[str, str]] = []
    for line in lines[2:]:
        parts = [part.strip() for part in line.strip('|').split('|')]
        if len(parts) < 3:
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
