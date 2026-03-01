"""MCP server for SSOT and rules lookups.

Responsibility: Search and read SSOT/rules markdown via MCP tools.
Usage: Run as an MCP server process for documentation queries.
Boundary: Reads local markdown files only.
"""

# ============================================================================
# Imports
# ============================================================================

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
from _shared import _extract_snippet  # noqa: E402
from _shared import _fastmcp  # noqa: E402
from _shared import _find_repo_root  # noqa: E402
from _shared import _iter_markdown_files  # noqa: E402
from _shared import _line_index_from_offset  # noqa: E402
from _shared import _read_text  # noqa: E402
from _shared import _score_matches  # noqa: E402
from _shared import _tokenize  # noqa: E402

# ============================================================================
# Config
# ============================================================================

APP_NAME = 'di-effect-ssot'
REPO_PATHS = _build_repo_paths(_find_repo_root(Path(__file__).resolve()))

mcp = _fastmcp(APP_NAME)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='di-effect SSOT MCP server.', add_completion=False)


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


@mcp.tool(name='ssot_search')
def _ssot_search(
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
    tokens = _tokenize(query)
    phrase = query.lower()
    results: List[Dict[str, object]] = []

    for path in _iter_targets(include_rules):
        text = _read_text(path)
        lower = text.lower()
        score, offset = _score_matches(lower, tokens, phrase)
        if score <= 0:
            continue
        lines = text.splitlines()
        line_index = _line_index_from_offset(text, offset)
        line_start, line_end, snippet = _extract_snippet(lines, line_index, context_lines)
        results.append(
            {
                'path': path.relative_to(REPO_PATHS.root).as_posix(),
                'score': score,
                'line_start': line_start,
                'line_end': line_end,
                'snippet': snippet,
            }
        )

    results.sort(key=lambda item: (item['score'], -item['line_start']), reverse=True)
    return {
        'query': query,
        'limit': limit,
        'results': results[: max(1, limit)],
    }


@mcp.tool(name='ssot_read')
def _ssot_read(path: str, start_line: int = 1, max_lines: int = 200) -> Dict[str, object]:
    """Read a repo-relative markdown file with line slicing.

    Args:
        path (str): Repo-relative path.
        start_line (int): 1-based start line.
        max_lines (int): Maximum lines to return.

    Returns:
        Dict[str, object]: Read result payload.
    """
    if start_line < 1:
        start_line = 1
    if max_lines < 1:
        max_lines = 1
    target = (REPO_PATHS.root / path).resolve()
    if not target.exists():
        return {'ok': False, 'error': f'Not found: {path}'}
    if REPO_PATHS.root not in target.parents and REPO_PATHS.root != target:
        return {'ok': False, 'error': f'Out of bounds: {path}'}
    text = _read_text(target)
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
def _ssot_paths() -> Dict[str, str]:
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


def _iter_targets(include_rules: bool) -> List[Path]:
    """Collect markdown targets under SSOT and optional rules.

    Args:
        include_rules (bool): Whether to include rules docs.

    Returns:
        List[Path]: Markdown file paths.
    """
    roots = [REPO_PATHS.ssot_root]
    if include_rules:
        roots.append(REPO_PATHS.rules_root)
    files: List[Path] = []
    for root in roots:
        files.extend(_iter_markdown_files(root))
    return files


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
