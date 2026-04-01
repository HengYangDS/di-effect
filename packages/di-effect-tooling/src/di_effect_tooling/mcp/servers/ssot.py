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
    target_limit = max(1, limit)
    path_targets, remaining_targets = _prioritize_targets(
        _iter_targets(include_rules),
        tokens,
        phrase,
        target_limit,
    )

    for path in path_targets:
        result = _search_target(path, tokens, phrase, context_lines)
        if result is not None:
            results.append(result)

    if len(results) < target_limit:
        for path in remaining_targets:
            result = _search_target(path, tokens, phrase, context_lines)
            if result is not None:
                results.append(result)

    results.sort(key=_score_sort_key, reverse=True)
    return {
        'query': query,
        'limit': limit,
        'results': results[:target_limit],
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


def _prioritize_targets(
    paths: List[Path],
    tokens: List[str],
    phrase: str,
    limit: int,
) -> tuple:
    """Sort target paths so likely matches are read first.

    Args:
        paths (List[Path]): Target markdown files.
        tokens (List[str]): Tokenized query terms.
        phrase (str): Lowercased full query phrase.
        limit (int): Requested result limit.

    Returns:
        tuple: Prioritized path list and remaining path list.
    """
    prioritized = []
    remaining = []
    for path in paths:
        path_score = _score_target_path(path, tokens, phrase)
        if path_score > 0:
            prioritized.append((path_score, path))
        else:
            remaining.append(path)
    prioritized.sort(key=_path_score_sort_key, reverse=True)
    path_limit = max(limit * 4, limit + 5)
    prioritized_paths = [path for _score, path in prioritized[:path_limit]]
    deferred_paths = [path for _score, path in prioritized[path_limit:]]
    return prioritized_paths, deferred_paths + remaining


def _search_target(
    path: Path,
    tokens: List[str],
    phrase: str,
    context_lines: int,
) -> Optional[Dict[str, object]]:
    """Search a single markdown target and build a result payload.

    Args:
        path (Path): Markdown file path.
        tokens (List[str]): Tokenized query terms.
        phrase (str): Lowercased full query phrase.
        context_lines (int): Snippet context line count.

    Returns:
        Optional[Dict[str, object]]: Search result payload when matched.
    """
    text = read_text(path)
    lower = text.lower()
    score, offset = score_matches(lower, tokens, phrase)
    if score <= 0:
        return None
    lines = text.splitlines()
    line_index = line_index_from_offset(text, offset)
    line_start, line_end, snippet = extract_snippet(lines, line_index, context_lines)
    return {
        'path': path.relative_to(REPO_PATHS.root).as_posix(),
        'score': score,
        'line_start': line_start,
        'line_end': line_end,
        'snippet': snippet,
    }


def _score_target_path(path: Path, tokens: List[str], phrase: str) -> int:
    """Score a target path string against the query.

    Args:
        path (Path): Markdown file path.
        tokens (List[str]): Tokenized query terms.
        phrase (str): Lowercased full query phrase.

    Returns:
        int: Path match score.
    """
    path_text = _relative_target_path(path).lower()
    score, _offset = score_matches(path_text, tokens, phrase)
    return score


def _path_score_sort_key(item: tuple) -> tuple:
    """Return a deterministic sort key for prioritized target paths.

    Args:
        item (tuple): ``(score, path)`` pair.

    Returns:
        tuple: Sort key favoring higher scores then shorter relative paths.
    """
    score, path = item
    relative = _relative_target_path(path)
    return (score, -len(relative), relative)


def _relative_target_path(path: Path) -> str:
    """Return a repo-relative target path when possible.

    Args:
        path (Path): Markdown file path.

    Returns:
        str: Repo-relative POSIX path or fallback absolute path text.
    """
    try:
        return path.relative_to(REPO_PATHS.root).as_posix()
    except ValueError:
        return path.as_posix()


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
