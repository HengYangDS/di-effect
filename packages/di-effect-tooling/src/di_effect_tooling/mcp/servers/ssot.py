"""MCP server for SSOT and rules lookups.

Responsibility: Search and read SSOT/rules markdown via MCP tools.
Usage: Run as an MCP server process for documentation queries.
Boundary: Reads local markdown files only.
"""

# ============================================================================
# Imports
# ============================================================================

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
from di_effect_tooling.mcp.servers.shared import extract_snippet
from di_effect_tooling.mcp.servers.shared import fastmcp
from di_effect_tooling.mcp.servers.shared import iter_markdown_files
from di_effect_tooling.mcp.servers.shared import line_index_from_offset
from di_effect_tooling.mcp.servers.shared import read_text
from di_effect_tooling.mcp.servers.shared import score_matches
from di_effect_tooling.mcp.servers.shared import tokenize

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'main',
    'run',
    'ssot_paths',
    'ssot_read',
    'ssot_search',
]

# ============================================================================
# Types and Constants
# ============================================================================

APP_NAME = 'di-effect-ssot'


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

app = typer.Typer(help='di-effect SSOT MCP server.', add_completion=False)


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


@mcp.tool(name='ssot_search')
def ssot_search(
    query: str,
    limit: int = 5,
    include_rules: bool = True,
    context_lines: int = 2,
) -> Dict[str, object]:
    """Search SSOT/rules markdown for a query and return ranked snippets.

    Args:
        query (str): Search query.
        limit (int): Max results to return.
        include_rules (bool): Whether to include rules docs.
        context_lines (int): Context lines to include.

    Returns:
        Dict[str, object]: Search results payload.
    """
    query = query.strip()
    tokens = tokenize(query)
    phrase = query.lower()
    results: List[Dict[str, object]] = []

    for path in _iter_targets(include_rules):
        text = read_text(path)
        lower = text.lower()
        score, offset = score_matches(lower, tokens, phrase)
        if score <= 0:
            continue
        lines = text.splitlines()
        line_index = line_index_from_offset(text, offset)
        line_start, line_end, snippet = extract_snippet(lines, line_index, context_lines)
        results.append(
            {
                'path': path.relative_to(REPO_PATHS.root).as_posix(),
                'score': score,
                'line_start': line_start,
                'line_end': line_end,
                'snippet': snippet,
            }
        )

    results.sort(key=_score_sort_key, reverse=True)
    return {
        'query': query,
        'limit': limit,
        'results': results[: max(1, limit)],
    }


@mcp.tool(name='ssot_read')
def ssot_read(path: str, start_line: int = 1, max_lines: int = 200) -> Dict[str, object]:
    """Read a repo-relative markdown file with line slicing.

    Args:
        path (str): Repo-relative path.
        start_line (int): 1-based start line.
        max_lines (int): Maximum lines to return.

    Returns:
        Dict[str, object]: Read result payload.
    """
    start_line = max(start_line, 1)
    max_lines = max(max_lines, 1)
    target = (REPO_PATHS.root / path).resolve()
    if not target.exists():
        return {'ok': False, 'error': f'Not found: {path}'}
    if REPO_PATHS.root not in target.parents and REPO_PATHS.root != target:
        return {'ok': False, 'error': f'Out of bounds: {path}'}
    text = read_text(target)
    lines = text.splitlines()
    start = start_line - 1
    end = min(len(lines), start + max_lines)
    return {
        'ok': True,
        'path': Path(path).as_posix(),
        'start_line': start + 1,
        'end_line': end,
        'content': '\n'.join(lines[start:end]),
    }


@mcp.tool(name='ssot_paths')
def ssot_paths() -> Dict[str, str]:
    """Return key repo roots for SSOT and rules.

    Returns:
        Dict[str, str]: Repo root paths.
    """
    return {
        'repo_root': REPO_PATHS.root.as_posix(),
        'ssot_root': REPO_PATHS.ssot_root.as_posix(),
        'rules_root': REPO_PATHS.rules_root.as_posix(),
    }


# ============================================================================
# Helpers
# ============================================================================


def _score_sort_key(item: Dict[str, object]) -> tuple:
    """Return sort key for search results.

    Args:
        item (Dict[str, object]): Search result item.

    Returns:
        tuple: Sort key (score, -line_start).
    """
    score = _coerce_int(item.get('score'))
    line_start = _coerce_int(item.get('line_start'))
    return (score, -line_start)


def _coerce_int(value: object) -> int:
    """Coerce a value to int.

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


def _iter_targets(include_rules: bool) -> List[Path]:
    """Collect markdown targets under SSOT and optional rules.

    Args:
        include_rules (bool): Whether to include rules docs.

    Returns:
        List[Path]: Markdown file paths.

    Notes:
        Helper.
    """
    roots = [REPO_PATHS.ssot_root]
    if include_rules:
        roots.append(REPO_PATHS.rules_root)
    files: List[Path] = []
    for root in roots:
        files.extend(iter_markdown_files(root))
    return files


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
